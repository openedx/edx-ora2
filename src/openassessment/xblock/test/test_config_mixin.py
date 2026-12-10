"""
Basic tests for configuration/feature toggles of the ORA XBlock.
"""

import itertools
from unittest import mock

import ddt
from django.test import TestCase
from edx_toggles.toggles import WaffleFlag, WaffleSwitch

from openassessment.xblock.config_mixin import (
    ConfigMixin,
    ALL_FILES_URLS,
    FEATURE_TOGGLES_BY_FLAG_NAME,
    WAFFLE_SWITCHES,
    TEAM_SUBMISSIONS,
    USER_STATE_UPLOAD_DATA,
    RUBRIC_REUSE,
    ENHANCED_STAFF_GRADER,
    SELECTABLE_LEARNER_WAITING_REVIEW,
)


class MockBlock(ConfigMixin):
    """
    Fixture class for testing ``ConfigMixin``.
    """
    location = mock.MagicMock()


@ddt.ddt
class ConfigMixinTest(TestCase):
    """
    Tests for configuration/feature-gating of ORA XBlocks.
    """
    @ddt.data(
        *list(itertools.product([True, False], repeat=3))
    )
    @ddt.unpack
    def test_team_submission_enabled(self, waffle_switch_input, waffle_flag_input, settings_input):
        """
        Team submissions are expected to be enabled if at least one of the following conditions holds:
          1) The team_submissions waffle switch is enabled.
          2) The team_submissions course waffle flag is enabled.
          3) The settings.ENABLE_ORA_TEAM_SUBMISSIONS value is True.
        """
        self._run_feature_toggle_test(
            TEAM_SUBMISSIONS,
            waffle_switch_input,
            waffle_flag_input,
            settings_input,
            'team_submissions_enabled',
        )

    @ddt.data(
        *list(itertools.product([True, False], repeat=3))
    )
    @ddt.unpack
    def test_user_state_upload_data_enabled(self, waffle_switch_input, waffle_flag_input, settings_input):
        """
        The user state data workaround is expected to be enabled if at least one of the following conditions holds:
          1) The user_state_upload_data waffle switch is enabled.
          2) The user_state_upload_data course waffle flag is enabled.
          3) The settings.ENABLE_ORA_USER_STATE_UPLOAD_DATA value is True.
        """
        self._run_feature_toggle_test(
            USER_STATE_UPLOAD_DATA,
            waffle_switch_input,
            waffle_flag_input,
            settings_input,
            'user_state_upload_data_enabled',
        )

    @ddt.data(
        *list(itertools.product([True, False], repeat=3))
    )
    @ddt.unpack
    def test_all_files_urls_enabled(self, waffle_switch_input, waffle_flag_input, settings_input):
        """
        The "all file urls" workaround is expected to be enabled if at least one of the following conditions holds:
          1) The all_files_urls waffle switch is enabled.
          2) The all_files_urls course waffle flag is enabled.
          3) The settings.ENABLE_ORA_ALL_FILE_URLS value is True.
        """
        self._run_feature_toggle_test(
            ALL_FILES_URLS,
            waffle_switch_input,
            waffle_flag_input,
            settings_input,
            'is_fetch_all_urls_waffle_enabled',
        )

    @ddt.data(
        (True, True),
        (False, False),
        (None, False),
    )
    @ddt.unpack
    def test_mobile_support_enabled(self, settings_input, expected_output):
        """
        The mobile support is expected to be enabled only if:
          1) The settings.ENABLE_ORA_MOBILE_SUPPORT value is True.
        """
        my_block = MockBlock()

        if settings_input is not None:
            with self.settings(ENABLE_ORA_MOBILE_SUPPORT=settings_input):
                self.assertEqual(expected_output, my_block.is_mobile_support_enabled)
        else:
            self.assertEqual(expected_output, my_block.is_mobile_support_enabled)

    @ddt.data(
        *list(itertools.product([True, False, None], repeat=3))
    )
    @ddt.unpack
    def test_rubric_reuse_enabled(self, waffle_switch_input, waffle_flag_input, settings_input):
        """
        The rubric reuse feature is expected to be enabled only if:
          1) The openresponseassessment.rubric_reuse waffle flag is enabled
          2) The settings.ENABLE_ORA_RUBRIC_REUSE value is True
        """
        self._run_feature_toggle_test(
            RUBRIC_REUSE,
            waffle_switch_input,
            waffle_flag_input,
            settings_input,
            'is_rubric_reuse_enabled',
        )

    @ddt.data(
        *list(itertools.product([True, False, None], repeat=3))
    )
    @ddt.unpack
    def test_enhanced_staff_grader_enabled(self, waffle_switch_input, waffle_flag_input, settings_input):
        """
        The enhanced staff grader feature is expected to be enabled only if:
          1) The openresponseassessment.enhanced_staff_grader waffle flag is enabled
          2) The settings.ENABLE_ENHANCED_STAFF_GRADER value is True
        """
        self._run_feature_toggle_test(
            ENHANCED_STAFF_GRADER,
            waffle_switch_input,
            waffle_flag_input,
            settings_input,
            'is_enhanced_staff_grader_enabled',
        )

    @ddt.data(
        *list(itertools.product([True, False, None], repeat=3))
    )
    @ddt.unpack
    def test_selectable_learner_waiting_review_enabled(self, waffle_switch_input, waffle_flag_input, settings_input):
        """
        The selectable learner waiting review feature is expected to be enabled only if:
          1) The settings.ENABLE_ORA_SELECTABLE_LEARNER_WAITING_REVIEW value is True
        """
        self._run_feature_toggle_test(
            SELECTABLE_LEARNER_WAITING_REVIEW,
            waffle_switch_input,
            waffle_flag_input,
            settings_input,
            'is_selectable_learner_waiting_review_enabled',
        )

    def test_feature_check_builds_no_toggles(self):
        """
        Repeated feature checks reuse the same toggles.
        """
        ConfigMixin().is_feature_enabled(TEAM_SUBMISSIONS)
        with mock.patch.object(WaffleSwitch, '_class_instances', set()) as switches, \
                mock.patch.object(WaffleFlag, '_class_instances', set()) as flags:
            ConfigMixin().is_feature_enabled(TEAM_SUBMISSIONS)
        self.assertEqual(switches | flags, set())

    def _run_feature_toggle_test(  # pylint: disable=too-many-positional-arguments
        self, flag_name, waffle_switch_input, waffle_flag_input, settings_input, feature_property
    ):
        """
        Any feature name is expected to be enabled if at least one of the following conditions holds:
          1) It's associated waffle switch is enabled.
          2) It's associated course waffle flag is enabled.
          3} It's associated waffle flag is enabled.
          4) The Django setting named for ``flag_name`` is True.
        """

        expected_output = True
        if not any((waffle_switch_input, waffle_flag_input, settings_input)):
            expected_output = False

        my_block = MockBlock()
        settings_feature_key = FEATURE_TOGGLES_BY_FLAG_NAME[flag_name]

        with mock.patch.object(
            WAFFLE_SWITCHES[flag_name], 'is_enabled', return_value=waffle_switch_input
        ) as mock_switch_is_enabled:
            with mock.patch(
                'openassessment.xblock.config_mixin.import_course_waffle_flag', autospec=True
            ) as mock_course_waffle_flag:
                MockCourseWaffleFlag = mock_course_waffle_flag.return_value
                MockCourseWaffleFlag.return_value.is_enabled.return_value = waffle_flag_input
                with self.settings(**{settings_feature_key: settings_input}):
                    self.assertEqual(expected_output, getattr(my_block, feature_property, None))
                mock_flag_instance = MockCourseWaffleFlag.return_value
                mock_flag_instance.is_enabled.assert_called_once_with(my_block.location.course_key)

        with mock.patch(
            'openassessment.xblock.config_mixin.import_waffle_flag', autospec=True
        ) as mock_waffle_flag:
            MockWaffleFlag = mock_waffle_flag.return_value
            MockWaffleFlag.return_value.is_enabled.return_value = waffle_flag_input
            with self.settings(**{settings_feature_key: settings_input}):
                self.assertEqual(expected_output, getattr(my_block, feature_property, None))

        if not waffle_flag_input:
            mock_switch_is_enabled.assert_called_once_with()
