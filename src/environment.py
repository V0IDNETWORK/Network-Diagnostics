from __future__ import annotations
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

def _find_executable(name: str, candidates: list[Path] | None=None) -> str | None:
    found = shutil.which(name)
    if found:
        return str(Path(found).resolve())
    for candidate in candidates or []:
        if candidate.is_file():
            return str(candidate.resolve())
    return None

def _android_studio_candidates() -> list[Path]:
    home = Path.home()
    values: list[Path] = []
    if os.name == 'nt':
        roots = [Path(os.environ.get('ProgramFiles', 'C:/Program Files')), Path(os.environ.get('LOCALAPPDATA', home / 'AppData/Local')) / 'Programs']
        for root in roots:
            values.extend((root / 'Android/Android Studio/bin/studio64.exe', root / 'Android Studio/bin/studio64.exe'))
    elif platform.system() == 'Darwin':
        values.extend((Path('/Applications/Android Studio.app/Contents/MacOS/studio'), home / 'Applications/Android Studio.app/Contents/MacOS/studio'))
    else:
        values.extend((Path('/opt/android-studio/bin/studio.sh'), Path('/usr/local/android-studio/bin/studio.sh'), home / 'android-studio/bin/studio.sh'))
        toolbox_root = home / '.local/share/JetBrains/Toolbox/apps/AndroidStudio/ch-0'
        if toolbox_root.is_dir():
            values.extend(sorted(toolbox_root.glob('*/bin/studio.sh'))[:5])
    studio_override = os.environ.get('ANDROID_STUDIO')
    if studio_override:
        override = Path(studio_override).expanduser()
        if override.is_dir():
            if os.name == 'nt':
                values.insert(0, override / 'bin/studio64.exe')
            elif platform.system() == 'Darwin':
                values.insert(0, override / 'Contents/MacOS/studio')
            else:
                values.insert(0, override / 'bin/studio.sh')
                values.insert(1, override / 'bin/studio')
        else:
            values.insert(0, override)
    return values

def _sdk_candidates(project_dir: Path | None = None) -> list[Path]:
    home = Path.home()
    values: list[Path] = []
    for key in ('ANDROID_SDK_ROOT', 'ANDROID_HOME'):
        value = os.environ.get(key)
        if value:
            values.append(Path(value).expanduser())
    if os.name == 'nt':
        values.append(Path(os.environ.get('LOCALAPPDATA', home / 'AppData/Local')) / 'Android/Sdk')
    elif platform.system() == 'Darwin':
        values.append(home / 'Library/Android/sdk')
    else:
        values.extend((home / 'Android/Sdk', home / 'Android/sdk'))
    if project_dir:
        for properties in (project_dir / 'local.properties', project_dir / 'android/local.properties'):
            if properties.is_file():
                try:
                    for line in properties.read_text(encoding='utf-8', errors='replace').splitlines():
                        key, separator, value = line.partition('=')
                        if separator and key.strip() == 'sdk.dir' and value.strip():
                            candidate = value.strip().replace('\\:', ':').replace('\\\\', '\\')
                            values.insert(0, Path(candidate).expanduser())
                except OSError:
                    pass
    unique: list[Path] = []
    seen: set[str] = set()
    for item in values:
        key = str(item.expanduser())
        if key not in seen:
            seen.add(key)
            unique.append(item.expanduser())
    return unique

def _run(command: list[str], cwd: Path | None=None, timeout: float=10.0) -> dict[str, Any]:
    launch_command = list(command)
    if os.name == 'nt' and Path(launch_command[0]).suffix.lower() in {'.bat', '.cmd'}:
        launch_command = [os.environ.get('COMSPEC', 'cmd.exe'), '/d', '/c', *launch_command]
    try:
        completed = subprocess.run(launch_command, cwd=str(cwd) if cwd else None, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', timeout=timeout, check=False, shell=False)
        output = completed.stdout.strip()
        return {'status': 'PASSED' if completed.returncode == 0 else 'NONZERO_EXIT', 'return_code': completed.returncode, 'output': output[-12000:]}
    except subprocess.TimeoutExpired as exc:
        raw = exc.stdout or ''
        if isinstance(raw, bytes):
            raw = raw.decode('utf-8', errors='replace')
        return {'status': 'TIMEOUT', 'return_code': None, 'output': str(raw)[-12000:]}
    except (OSError, ValueError) as exc:
        return {'status': 'ERROR', 'return_code': None, 'output': str(exc)[:2000]}

def _tool_specs() -> list[tuple[str, str, list[str]]]:
    return [('Python', sys.executable, ['--version']), ('Flutter SDK', 'flutter', ['--version', '--machine']), ('Dart SDK', 'dart', ['--version']), ('Java JDK', 'java', ['-version']), ('Kotlin Compiler', 'kotlinc', ['-version']), ('Gradle', 'gradle', ['--version']), ('Maven', 'mvn', ['--version']), ('Android Debug Bridge', 'adb', ['version']), ('Android SDK Manager', 'sdkmanager', ['--version']), ('Android Emulator', 'emulator', ['-version']), ('Node.js', 'node', ['--version']), ('npm', 'npm', ['--version']), ('Docker', 'docker', ['--version']), ('.NET SDK', 'dotnet', ['--version']), ('Git', 'git', ['--version']), ('Visual Studio Code', 'code', ['--version']), ('JetBrains Toolbox', 'jetbrains-toolbox', ['--version'])]

def _tool_candidates(name: str, sdk_root: Path | None) -> list[Path]:
    suffix = '.bat' if os.name == 'nt' else ''
    executable = '.exe' if os.name == 'nt' else ''
    values: list[Path] = []
    roots = {
        'flutter': (os.environ.get('FLUTTER_ROOT'), os.environ.get('FLUTTER_HOME')),
        'dart': (os.environ.get('DART_SDK'),),
        'java': (os.environ.get('JAVA_HOME'),),
        'gradle': (os.environ.get('GRADLE_HOME'),),
        'kotlinc': (os.environ.get('KOTLIN_HOME'),),
        'mvn': (os.environ.get('MAVEN_HOME'),),
        'dotnet': (os.environ.get('DOTNET_ROOT'),),
    }
    for value in roots.get(name, ()):
        if value:
            root = Path(value).expanduser()
            values.extend((root / 'bin' / f'{name}{executable}', root / 'bin' / f'{name}{suffix}'))
    if sdk_root:
        values.extend((sdk_root / 'platform-tools' / f'adb{executable}', sdk_root / 'emulator' / f'emulator{executable}', sdk_root / 'cmdline-tools/latest/bin' / f'sdkmanager{suffix}', sdk_root / 'tools/bin' / f'sdkmanager{suffix}'))
    return values

def _sdk_inventory(root: Path | None) -> dict[str, Any]:
    if root is None:
        return {'status': 'NOT_FOUND', 'path': None, 'platforms': [], 'build_tools': [], 'components': {}}
    component_paths = {'platform_tools': root / 'platform-tools', 'build_tools': root / 'build-tools', 'platforms': root / 'platforms', 'emulator': root / 'emulator', 'cmdline_tools': root / 'cmdline-tools', 'system_images': root / 'system-images', 'licenses': root / 'licenses'}
    components = {name: path.exists() for name, path in component_paths.items()}

    def child_names(path: Path) -> list[str]:
        if not path.is_dir():
            return []
        try:
            return sorted((item.name for item in path.iterdir() if item.is_dir()))[:30]
        except OSError:
            return []
    return {'status': 'FOUND', 'path': str(root.resolve()), 'platforms': child_names(component_paths['platforms']), 'build_tools': child_names(component_paths['build_tools']), 'system_images': child_names(component_paths['system_images']), 'components': components}

def _project_inventory(project_dir: Path) -> dict[str, Any]:
    files = {'flutter_manifest': ('pubspec.yaml',), 'gradle_settings': ('settings.gradle', 'settings.gradle.kts', 'android/settings.gradle', 'android/settings.gradle.kts'), 'gradle_build': ('build.gradle', 'build.gradle.kts', 'android/build.gradle', 'android/build.gradle.kts', 'android/app/build.gradle', 'android/app/build.gradle.kts'), 'android_manifest': ('app/src/main/AndroidManifest.xml', 'src/main/AndroidManifest.xml', 'android/app/src/main/AndroidManifest.xml'), 'android_local_properties': ('local.properties', 'android/local.properties'), 'flutter_tests': ('test',)}
    detected: dict[str, bool] = {}
    for key, names in files.items():
        detected[key] = any(((project_dir / name).exists() for name in names))
    wrapper_names = ('gradlew.bat', 'gradlew', 'android/gradlew.bat', 'android/gradlew')
    wrapper = next((project_dir / name for name in wrapper_names if (project_dir / name).is_file()), None)
    detected['gradle_wrapper'] = wrapper is not None
    return {'path': str(project_dir.resolve()), 'flutter_project': detected['flutter_manifest'], 'android_gradle_project': detected['gradle_settings'] or detected['gradle_build'], 'gradle_wrapper': str(wrapper.resolve()) if wrapper else None, 'markers': detected}

def _run_project_checks(project_dir: Path, project: dict[str, Any], tools: dict[str, dict[str, Any]], timeout: float) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    flutter = tools.get('Flutter SDK', {})
    if project['flutter_project']:
        executable = flutter.get('path')
        if executable:
            checks.append({'name': 'Flutter static analysis', 'command': 'flutter analyze --no-pub', **_run([executable, 'analyze', '--no-pub'], project_dir, timeout)})
            if project['markers'].get('flutter_tests'):
                checks.append({'name': 'Flutter unit/widget tests', 'command': 'flutter test --no-pub', **_run([executable, 'test', '--no-pub'], project_dir, timeout)})
            else:
                checks.append({'name': 'Flutter unit/widget tests', 'command': 'flutter test --no-pub', 'status': 'SKIPPED', 'return_code': None, 'output': 'No test/ directory was detected.'})
        else:
            checks.append({'name': 'Flutter project checks', 'command': 'flutter analyze --no-pub; flutter test --no-pub', 'status': 'SKIPPED', 'return_code': None, 'output': 'Flutter SDK executable was not found.'})
    wrapper = project.get('gradle_wrapper')
    if project['android_gradle_project'] and wrapper:
        task = 'testDebugUnitTest' if project['markers'].get('android_manifest') else 'test'
        wrapper_path = Path(wrapper)
        command = [str(wrapper_path), task, '--offline']
        if os.name == 'nt' and wrapper_path.suffix.lower() in {'.bat', '.cmd'}:
            command = [os.environ.get('COMSPEC', 'cmd.exe'), '/d', '/c', *command]
        label = 'Android unit tests (offline)' if task == 'testDebugUnitTest' else 'Gradle project tests (offline)'
        checks.append({'name': label, 'command': f'gradlew {task} --offline', **_run(command, wrapper_path.parent, timeout)})
    elif project['android_gradle_project']:
        checks.append({'name': 'Gradle project tests (offline)', 'command': 'gradlew test --offline', 'status': 'SKIPPED', 'return_code': None, 'output': 'No Gradle wrapper was detected; a global Gradle installation is not invoked for project builds.'})
    if not project['flutter_project'] and (not project['android_gradle_project']):
        checks.append({'name': 'Project test discovery', 'command': 'local project inspection', 'status': 'SKIPPED', 'return_code': None, 'output': 'No Flutter or Gradle project markers were detected in the selected directory.'})
    return checks

def run_environment_diagnostics(project_dir: str | Path | None=None, run_project_tests: bool=False, run_flutter_doctor: bool=False, timeout: float=180.0) -> dict[str, Any]:
    root = Path(project_dir or Path.cwd()).expanduser().resolve()
    if not root.is_dir():
        raise ValueError(f'Project directory does not exist: {root}')
    sdk_root = next((item for item in _sdk_candidates(root) if item.is_dir()), None)
    tools: dict[str, dict[str, Any]] = {}
    specs = _tool_specs()
    for label, name, arguments in specs:
        candidates = _tool_candidates(name, sdk_root)
        path = _find_executable(name, candidates)
        if label == 'Python':
            path = sys.executable
        entry: dict[str, Any] = {'detected': bool(path), 'path': path, 'status': 'AVAILABLE' if path else 'NOT_FOUND'}
        if path:
            probe = _run([path, *arguments], timeout=15.0)
            entry['probe'] = probe
            entry['version'] = probe.get('output', '').splitlines()[0][:500] if probe.get('output') else None
            if label == 'Flutter SDK' and probe.get('output'):
                try:
                    parsed = json.loads(probe['output'])
                    entry['version'] = parsed.get('frameworkVersion') or entry['version']
                    entry['channel'] = parsed.get('channel')
                    entry['dart_version'] = parsed.get('dartSdkVersion')
                except (json.JSONDecodeError, AttributeError):
                    pass
        tools[label] = entry
    studio = _find_executable('studio', _android_studio_candidates())
    if not studio:
        for candidate in _android_studio_candidates():
            if candidate.exists():
                studio = str(candidate.resolve())
                break
    tools['Android Studio'] = {'detected': bool(studio), 'path': studio, 'status': 'AVAILABLE' if studio else 'NOT_FOUND'}
    sdk = _sdk_inventory(sdk_root)
    if sdk_root:
        for label in ('Android Debug Bridge', 'Android SDK Manager', 'Android Emulator'):
            if not tools[label]['detected']:
                for name, arguments in _tool_specs():
                    if label == name:
                        path = _find_executable(name, _tool_candidates(name, sdk_root))
                        if path:
                            tools[label] = {'detected': True, 'path': path, 'status': 'AVAILABLE', 'probe': _run([path, *arguments], timeout=15.0)}
                        break
    project = _project_inventory(root)
    proxy = {key: bool(os.environ.get(key)) for key in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY', 'http_proxy', 'https_proxy', 'all_proxy', 'no_proxy')}
    result: dict[str, Any] = {'generated_platform': platform.platform(), 'python_version': platform.python_version(), 'project': project, 'tools': tools, 'android_sdk': sdk, 'proxy_environment': proxy, 'project_checks': []}
    adb = tools.get('Android Debug Bridge', {})
    if adb.get('path'):
        result['adb_devices'] = _run([adb['path'], 'devices', '-l'], timeout=12.0)
    emulator = tools.get('Android Emulator', {})
    if emulator.get('path'):
        result['android_avds'] = _run([emulator['path'], '-list-avds'], timeout=12.0)
    if run_flutter_doctor:
        flutter_path = tools.get('Flutter SDK', {}).get('path')
        result['flutter_doctor'] = _run([flutter_path, 'doctor', '-v'], timeout=timeout) if flutter_path else {'status': 'SKIPPED', 'return_code': None, 'output': 'Flutter SDK executable was not found.'}
    if run_project_tests:
        result['project_checks'] = _run_project_checks(root, project, tools, timeout)
    return result
