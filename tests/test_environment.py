import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from src.environment import _project_inventory, _run, _run_project_checks, run_environment_diagnostics

class EnvironmentDiagnosticsTests(unittest.TestCase):

    def test_project_inventory_detects_flutter_and_gradle_markers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'pubspec.yaml').write_text('name: sample\n', encoding='utf-8')
            (root / 'settings.gradle.kts').write_text('', encoding='utf-8')
            (root / 'gradlew').write_text('', encoding='utf-8')
            (root / 'test').mkdir()
            (root / 'app/src/main').mkdir(parents=True)
            (root / 'app/src/main/AndroidManifest.xml').write_text('<manifest />', encoding='utf-8')
            result = _project_inventory(root)
            self.assertTrue(result['flutter_project'])
            self.assertTrue(result['android_gradle_project'])
            self.assertIsNotNone(result['gradle_wrapper'])
            self.assertTrue(result['markers']['flutter_tests'])
            self.assertTrue(result['markers']['android_manifest'])

    @patch('src.environment._run', return_value={'status': 'PASSED', 'return_code': 0, 'output': 'ok'})
    def test_project_checks_disable_dependency_resolution(self, run):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'pubspec.yaml').write_text('name: sample\n', encoding='utf-8')
            (root / 'test').mkdir()
            (root / 'settings.gradle').write_text('', encoding='utf-8')
            (root / 'gradlew').write_text('', encoding='utf-8')
            (root / 'app/src/main').mkdir(parents=True)
            (root / 'app/src/main/AndroidManifest.xml').write_text('<manifest />', encoding='utf-8')
            project = _project_inventory(root)
            tools = {'Flutter SDK': {'path': '/tools/flutter'}}
            checks = _run_project_checks(root, project, tools, 20)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertEqual(len(checks), 3)
            self.assertIn('--no-pub', commands[0])
            self.assertIn('--no-pub', commands[1])
            self.assertIn('--offline', commands[2])
            self.assertIn('testDebugUnitTest', commands[2])



    def test_flutter_project_finds_nested_android_gradle_wrapper(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'pubspec.yaml').write_text('name: sample\n', encoding='utf-8')
            android = root / 'android'
            android.mkdir()
            (android / 'settings.gradle.kts').write_text('', encoding='utf-8')
            (android / 'gradlew').write_text('', encoding='utf-8')
            (android / 'app/src/main').mkdir(parents=True)
            (android / 'app/src/main/AndroidManifest.xml').write_text('<manifest />', encoding='utf-8')
            result = _project_inventory(root)
            self.assertTrue(result['flutter_project'])
            self.assertTrue(result['android_gradle_project'])
            self.assertTrue(result['markers']['android_manifest'])
            self.assertTrue(result['gradle_wrapper'].endswith('/android/gradlew'))

    def test_android_sdk_can_be_discovered_from_local_properties(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            sdk = project / 'android-sdk'
            sdk.mkdir()
            (project / 'local.properties').write_text(f'sdk.dir={sdk}\n', encoding='utf-8')
            from src.environment import _sdk_candidates
            candidates = _sdk_candidates(project)
            self.assertEqual(candidates[0], sdk)

    @patch('src.environment.subprocess.run', return_value=SimpleNamespace(returncode=0, stdout='tool 1.0'))
    def test_command_runner_never_uses_shell(self, run):
        result = _run(['tool', '--version'])
        self.assertEqual(result['status'], 'PASSED')
        self.assertFalse(run.call_args.kwargs['shell'])

    @patch('src.environment.subprocess.run', side_effect=__import__('subprocess').TimeoutExpired(['tool'], 1))
    def test_command_runner_reports_timeout(self, _run_mock):
        result = _run(['tool', '--version'], timeout=1)
        self.assertEqual(result['status'], 'TIMEOUT')

    @patch('src.environment._tool_specs', return_value=[])
    @patch('src.environment._find_executable', return_value=None)
    @patch('src.environment._android_studio_candidates', return_value=[])
    @patch('src.environment._sdk_candidates', return_value=[])
    def test_environment_inventory_handles_missing_tools(self, _sdk, _studio, _find, _specs):
        with tempfile.TemporaryDirectory() as directory:
            result = run_environment_diagnostics(directory)
            self.assertEqual(result['android_sdk']['status'], 'NOT_FOUND')
            self.assertEqual(result['project']['flutter_project'], False)
            self.assertEqual(result['tools']['Android Studio']['status'], 'NOT_FOUND')
            self.assertIn('proxy_environment', result)
if __name__ == '__main__':
    unittest.main()
