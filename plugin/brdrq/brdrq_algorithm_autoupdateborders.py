# -*- coding: utf-8 -*-

"""
***************************************************************************
*   name: brdrQ - AutoUpdateBorders
*   author: Karel Dieussaert
*   Docs, history & and Code- repo: https://github.com/OnroerendErfgoed/brdrQ/

MIT LICENSE:
Copyright (c) 2023-2024 Flanders Heritage Agency

Permission is hereby granted, free of charge, to any person obtaining a copy of this
software and associated documentation files (the "Software"), to deal in the Software
without restriction, including without limitation the rights to use, copy, modify,
merge, publish, distribute, sublicense, and/or sell copies of the Software,
and to permit persons to whom the Software is furnished to do so, subject to the
following conditions:

The above copyright notice and this permission notice shall be included in all copies
or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A
PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT
HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR
THE USE OR OTHER DEALINGS IN THE SOFTWARE.
***************************************************************************
"""
from datetime import datetime

from brdr.be.grb.grb import update_featurecollection_to_actual_grb
from brdr.constants import BASE_METADATA_FIELD_NAME
from brdr.enums import OpenDomainStrategy, FullReferenceStrategy, SnapStrategy
from brdr.loader import DictLoader
from qgis.PyQt.QtCore import QCoreApplication
from qgis.core import Qgis
from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingException
from qgis.core import QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterFile
from qgis.core import (
    QgsProcessingParameterNumber,
)
from qgis.core import QgsProject

from .brdrq_config import show_grb_tools
from .brdrq_help import apply_parameter_help, concept_links_html
from .brdrq_algorithm_common import (
    BRDR_MAX_WORKERS,
    SettingSpec,
    assign_parameters,
    load_settings,
    save_settings,
    IdChecker,
    add_boolean_parameter,
    add_enum_parameter,
    add_feature_source_parameter,
    add_field_parameter,
    add_file_parameter,
    add_number_parameter,
    add_standard_result_outputs,
    build_aligner,
    build_processor,
    get_log_feedback,
    BrdrWarningCollector,
    get_prediction_strategy_options,
    load_grb_reference_layer,
    validate_relevant_distance,
    processing_output_value,
    resolve_thematic_layer_and_crs,
    sanitize_enum_defaults,
    metadata_field_messages,
    summarize_update_result,
    update_summary_messages,
)
from .brdrq_utils import (
    read_metadata_value,
    geom_qgis_to_shapely,
    featurecollection_to_layer,
    warn_if_result_split,
    get_workfolder,
    GRB_TYPES,
    grb_label_for_index,
    thematic_preparation,
    ENUM_PREDICTION_STRATEGY_OPTIONS,
    PredictionStrategy,
    ENUM_FULL_REFERENCE_STRATEGY_OPTIONS,
    ENUM_OD_STRATEGY_OPTIONS,
    ENUM_SNAP_STRATEGY_OPTIONS,
    get_reference_params,
    get_processor_by_id,
    Processor,
    ENUM_PROCESSOR_OPTIONS,
    write_setting,
    read_setting,
    get_valid_layer,
    generate_correction_layer,
    generate_not_changed_layer,
    not_changed_summary_message,
    add_state_fields_to_result_layer,
    BRDRQ_STATE_FIELDNAME,
    set_layer_visibility,
    move_to_group,
    remove_empty_features_from_diff_layers,
)


class AutoUpdateBordersProcessingAlgorithm(QgsProcessingAlgorithm):
    """
    Script to auto-update geometries that are aligned to an old GRB-referencelayer the actual GRB-referencelayer.
    Documentation can be found at: https://github.com/OnroerendErfgoed/brdrQ/
    """

    # Constants used to refer to parameters and outputs. They will be
    # used when calling the algorithm from another algorithm, or when
    # calling from the QGIS console.

    INPUT_THEMATIC = "INPUT_THEMATIC"  # reference to the combobox for choosing the thematic input layer
    LAYER_THEMATIC = None  # reference to the thematic input QgisVectorLayer
    ID_THEME_BRDRQ_FIELDNAME = None
    GRB_TYPE = None
    CRS = None
    OD_STRATEGY = None
    SNAP_STRATEGY = None
    THRESHOLD_OVERLAP_PERCENTAGE = None
    REVIEW_PERCENTAGE = None  # default - features that changes more than this % wil be moved to review lisr
    RELEVANT_DISTANCE = None
    PROCESSOR = None
    WORKFOLDER = None
    PREDICTION_STRATEGY = None
    FULL_REFERENCE_STRATEGY = None
    GENERATE_CORRECTION_LAYER = None
    LOAD_OUTPUT_LAYERS = None
    GENERATE_NOT_CHANGED_LAYER = None
    LOG_INFO = None
    METADATA_FIELDNAME = None

    # Non UI -  parameters
    CORR_DISTANCE = 0.01  # default CORR_DISTANCE for the aligner
    MULTI_AS_SINGLE_MODUS = True  # default MULTI_AS_SINGLE_MODUS for the aligner

    PREFIX = "brdrQ_"
    SUFFIX = ""  # parameter for composing a suffix for the layers
    LAYER_RESULT = (
        PREFIX + "RESULT"  # parameter that holds the TOC layername of the result
    )
    LAYER_RESULT_DIFF = (
        PREFIX + "DIFF"  # parameter that holds the TOC layername of the resulting diff
    )
    LAYER_RESULT_DIFF_PLUS = (
        PREFIX + "DIFF_PLUS"  # parameter that holds the TOC layername of the resulting diff_plus
    )
    LAYER_RESULT_DIFF_MIN = (
        PREFIX + "DIFF_MIN"  # parameter that holds the TOC layername of the resulting diff_min
    )
    LAYER_NOT_CHANGED = "NOT_CHANGED"  # TOC layername of the optional not_changed layer
    LAYER_CORRECTION = (
        "CORRECTION"  # parameter that holds the TOC layername of the correction_layer
    )
    GROUP_LAYER = PREFIX + "GRB_UPDATE"

    # Every setting of this algorithm, described once: attribute, processing
    # parameter, saved-settings key, built-in default (see SettingSpec).
    SETTINGS = (
        SettingSpec("default_theme_layer", "INPUT_THEMATIC", "theme_layer", "themelayer"),
        SettingSpec("default_theme_layer_id", "COMBOBOX_ID_THEME", "default_theme_layer_id", "id"),
        SettingSpec("default_reference", "ENUM_REFERENCE", "default_reference", 0),
        SettingSpec("default_relevant_distance", "RELEVANT_DISTANCE", "relevant_distance", 3, cast=float),
        SettingSpec("default_prediction_strategy", "PREDICTION_STRATEGY", "default_prediction_strategy", 1),
        SettingSpec("default_full_reference_strategy", "FULL_REFERENCE_STRATEGY", "default_full_reference_strategy", 2),
        SettingSpec("default_processor", "ENUM_PROCESSOR", "default_processor", 0),
        SettingSpec("default_od_strategy", "ENUM_OD_STRATEGY", "default_od_strategy", 3),
        SettingSpec("default_snap_strategy", "ENUM_SNAP_STRATEGY", "default_snap_strategy", 1),
        SettingSpec("default_threshold_overlap_percentage", "THRESHOLD_OVERLAP_PERCENTAGE", "default_threshold_overlap_percentage", 50),
        SettingSpec("default_workfolder", "WORK_FOLDER", "default_workfolder", "brdrQ", global_only=True),
        SettingSpec("default_review_percentage", "REVIEW_PERCENTAGE", "default_review_percentage", 10),
        SettingSpec("default_generate_correction_layer", "GENERATE_CORRECTION_LAYER", "default_generate_correction_layer", True),
        SettingSpec("default_load_output_layers", "LOAD_OUTPUT_LAYERS", "default_load_output_layers", True),
        SettingSpec("default_metadata_field", "METADATA_FIELD", "default_metadata_field", BASE_METADATA_FIELD_NAME),
        SettingSpec("default_extra_logging", "LOG_INFO", "default_extra_logging", False),
        SettingSpec("default_generate_not_changed_layer", "GENERATE_NOT_CHANGED_LAYER", "default_generate_not_changed_layer", False),
    )

    def flags(self):
        flags = super().flags() | QgsProcessingAlgorithm.Flag.FlagNoThreading
        if not show_grb_tools():
            # Settings > "Show Flanders (GRB) tools" off: only hide it from the
            # Toolbox; it stays usable in models and with processing.run().
            flags |= QgsProcessingAlgorithm.Flag.FlagHideFromToolbox
        return flags

    @staticmethod
    def tr(string):
        """
        Returns a translatable string with the self.tr() function.
        """
        return QCoreApplication.translate("Processing", string)

    def createInstance(self):
        return AutoUpdateBordersProcessingAlgorithm()

    def name(self):
        """
        Returns the algorithm name, used for identifying the algorithm. This
        string should be fixed for the algorithm, and must not be localised.
        The name should be unique within each provider. Names should contain
        lowercase alphanumeric characters only and no spaces or other
        formatting characters.
        """
        return "brdrqautoupdateborders"

    def displayName(self):
        """
        Returns the translated algorithm name, which should be used for any
        user-visible display of the algorithm name.
        """
        return self.tr("brdrQ - GRB Updater (bulk)")

    def group(self):
        """
        Returns the name of the group this algorithm belongs to. This stringgeom
        should be localised.
        """
        return self.tr("brdrQ - Flanders (GRB)")

    def groupId(self):
        """
        Returns the unique ID of the group this algorithm belongs to. This
        string should be fixed for the algorithm, and must not be localised.
        The group id should be unique within each provider. Group id should
        contain lowercase alphanumeric characters only and no spaces or other
        formatting characters.
        """
        return "brdrq_grb"

    def helpString(self):
        """Same text as the short help."""
        return self.shortHelpString()

    def shortHelpString(self):
        """
        Returns a localised short helper string for the algorithm: what it does, what
        the outputs are and when to use predictions.
        """
        return (
            "<p>"
            + self.tr(
                "Updates geometries that were aligned to an older version of the GRB "
                "(Flanders) to the current GRB. Only the features that are affected by "
                "GRB changes since the earlier alignment are realigned, based on "
                "predictions and on the brdr_metadata of that earlier alignment."
            )
            + "</p><p><b>"
            + self.tr("Outputs")
            + "</b><br>"
            + self.tr(
                "RESULT: the updated layer. DIFF: what changed (DIFF_PLUS added, DIFF_MIN "
                "removed). CORRECTION: a copy of your layer with the workflow state "
                "(brdrq_state) to review and copy back."
            )
            + " "
            + self.tr("The fields of the outputs are explained in")
            + " <a href='https://onroerenderfgoed.github.io/brdrQ/output-attributes.html'>"
            + self.tr("Output layers and fields")
            + "</a>.</p><p><b>"
            + self.tr("Predictions")
            + "</b><br>"
            + self.tr(
                "This tool always works with predictions: the result is calculated for a "
                "range of distances up to the relevant distance and only stable results "
                "are kept. Choose the field with brdr_metadata of the earlier alignment "
                "as metadata field to only check the changes since that date."
            )
            + "</p><p><b>"
            + self.tr("More information")
            + "</b></p>"
            + concept_links_html(
                ["relevant_distance", "metadata", "predictions", "output_layers"]
            )
            + "<p><a href='https://onroerenderfgoed.github.io/brdrQ/autoupdateborders.html'>"
            + "https://onroerenderfgoed.github.io/brdrQ/autoupdateborders.html</a></p>"
        )

    def helpUrl(self):
        """Returns the url of the documentation of the algorithm."""
        return "https://onroerenderfgoed.github.io/brdrQ/autoupdateborders.html"

    def initAlgorithm(self, config=None):
        """
        Here we define the inputs and output of the algorithm, along
        with some other properties.
        """
        # Read settings saved to project/profile
        self.read_default_settings()

        # standard parameters
        add_feature_source_parameter(
            algorithm=self,
            name=self.INPUT_THEMATIC,
            description='<b>THEMATIC DATA</b><br><i style="color: gray;">Choose your thematic layer to align and its unique ID</i><br><br>Thematic Layer',
            geometry_types=[QgsProcessing.SourceType.TypeVectorAnyGeometry],
            default_value=self.default_theme_layer,
        )
        add_field_parameter(
            algorithm=self,
            name="COMBOBOX_ID_THEME",
            description="Thematic ID (unique!)",
            default_value=self.default_theme_layer_id,
            parent_layer_parameter_name=self.INPUT_THEMATIC,
        )
        add_enum_parameter(
            algorithm=self,
            name="ENUM_REFERENCE",
            description='<br><b>REFERENCE DATA</b><br><i style="color: gray;">Choose the GRB reference data. The data will be downloaded on-the-fly </i>',
            options=GRB_TYPES,
            default_value=self.default_reference,
        )
        add_number_parameter(
            algorithm=self,
            name="RELEVANT_DISTANCE",
            description='<br><b>RELEVANT DISTANCE (units: meter)</b><br><i style="color: gray;">This distance in meters determines what the max amount of change will be allowed when aligning your data</i><br><br>Relevant distance (m)',
            number_type=QgsProcessingParameterNumber.Type.Double,
            default_value=self.default_relevant_distance,
            min_value=0,
        )

        # ADVANCED INPUT
        add_enum_parameter(
            algorithm=self,
            name="PREDICTION_STRATEGY",
            description='<br><b>PREDICTION-SETTINGS</b><br><i style="color: gray;">The prediction strategy determines which predictions are returned in the output: All predictions, only the BEST prediction, or the ORIGINAL if there are multiple predictions</i>Prediction Strategy',
            options=ENUM_PREDICTION_STRATEGY_OPTIONS,
            default_value=self.default_prediction_strategy,
            advanced=True,
        )
        add_enum_parameter(
            algorithm=self,
            name="FULL_REFERENCE_STRATEGY",
            description='<br>Full Reference Strategy<br><i style="color: gray;">When using Predictions, the Full Reference strategy determines how predictions are handled that are fully covered by reference-data </i>',
            options=ENUM_FULL_REFERENCE_STRATEGY_OPTIONS,
            default_value=self.default_full_reference_strategy,
            advanced=True,
        )
        add_enum_parameter(
            algorithm=self,
            name="ENUM_PROCESSOR",
            description='<br><b>PROCESSOR_SETTINGS</b><br><i style="color: gray;">These settings determine the Processor (algorithm) & Processing-parameters to execute the alignment</i><br><br>Processor',
            options=ENUM_PROCESSOR_OPTIONS,
            default_value=self.default_processor,
            advanced=True,
        )
        add_enum_parameter(
            algorithm=self,
            name="ENUM_OD_STRATEGY",
            description='<br>Open Domain Strategy<br><i style="color: gray;">Strategy how the processing-algorithm handles the parts that are not covered by reference features (=Open Domain). You can choose to Exclude, Leave it AS IS, or ALIGN it to the reference features</i>',
            options=ENUM_OD_STRATEGY_OPTIONS,
            default_value=self.default_od_strategy,
            advanced=True,
        )
        add_enum_parameter(
            algorithm=self,
            name="ENUM_SNAP_STRATEGY",
            description='<br>Snap Strategy<br><i style="color: gray;">Strategy for snapping to reference vertices when processing line/point geometries</i>',
            options=ENUM_SNAP_STRATEGY_OPTIONS,
            default_value=self.default_snap_strategy,
            advanced=True,
        )
        add_number_parameter(
            algorithm=self,
            name="THRESHOLD_OVERLAP_PERCENTAGE",
            description='<br>Threshold overlap percentage<br><i style="color: gray;">In the exceptional case that the algorithm cannot determine if a reference feature is relevant, this fallback-parameter is used to determine to include/exclude a reference based on overlap-percentage</i>',
            number_type=QgsProcessingParameterNumber.Type.Integer,
            default_value=self.default_threshold_overlap_percentage,
            min_value=0,
            max_value=100,
            advanced=True,
        )
        add_field_parameter(
            algorithm=self,
            name="METADATA_FIELD",
            description="brdr_metadata field (optional; field that holds brdr_metadata, used for a better prediction)",
            default_value=self.default_metadata_field,
            parent_layer_parameter_name=self.INPUT_THEMATIC,
            optional=True,
            advanced=True,
        )
        add_file_parameter(
            algorithm=self,
            name="WORK_FOLDER",
            description='<br><b>OUTPUT SETTINGS</b><br><i style="color: gray;"> Settings to determine how the output will appear</i><br><br>Work Folder',
            behavior=QgsProcessingParameterFile.Behavior.Folder,
            default_value=self.default_workfolder,
            optional=True,
            advanced=True,
        )
        add_number_parameter(
            algorithm=self,
            name="REVIEW_PERCENTAGE",
            description='<br>REVIEW_PERCENTAGE (%)<br><i style="color: gray;">results with a higher change % move to review-list </i>',
            number_type=QgsProcessingParameterNumber.Type.Integer,
            default_value=self.default_review_percentage,
            min_value=0,
            max_value=100,
            advanced=True,
        )
        add_boolean_parameter(
            algorithm=self,
            name="GENERATE_CORRECTION_LAYER",
            description="Generate CORRECTION review/workflow layer",
            help_text=(
                "Creates an optional copy of the thematic layer with brdrq_state "
                "for review workflows. Disable this when you only need RESULT and "
                "DIFF layers."
            ),
            default_value=self.default_generate_correction_layer,
            advanced=True,
        )
        add_boolean_parameter(
            algorithm=self,
            name="LOAD_OUTPUT_LAYERS",
            description="Load created layers in QGIS project",
            help_text=(
                "Adds RESULT, DIFF and optional CORRECTION layers to the QGIS layer "
                "tree. Disable this when the algorithm is used as an intermediate "
                "step in Model Designer; outputs are still returned to the model."
            ),
            default_value=self.default_load_output_layers,
            advanced=True,
        )
        add_boolean_parameter(
            algorithm=self,
            name="LOG_INFO",
            description="Write extra logging (from brdr-log)",
            default_value=self.default_extra_logging,
            advanced=True,
        )
        add_boolean_parameter(
            algorithm=self,
            name="GENERATE_NOT_CHANGED_LAYER",
            description="Generate NOT_CHANGED layer",
            help_text=(
                "Creates an extra layer with the features of the thematic layer "
                "whose state is not_changed, with their original attributes and "
                "geometry. Features that are not affected by GRB changes are included."
            ),
            default_value=self.default_generate_not_changed_layer,
            advanced=True,
        )

        # OUTPUT

        add_standard_result_outputs(
            algorithm=self,
            layer_result=self.LAYER_RESULT,
            layer_result_diff=self.LAYER_RESULT_DIFF,
            layer_result_diff_plus=self.LAYER_RESULT_DIFF_PLUS,
            layer_result_diff_min=self.LAYER_RESULT_DIFF_MIN,
            layer_correction=self.LAYER_CORRECTION,
            layer_not_changed=self.LAYER_NOT_CHANGED,
        )

        apply_parameter_help(self)

    def processAlgorithm(self, parameters, context, feedback):
        """
        Here is where the processing itself takes place.
        """

        feedback_steps = 6
        feedback = QgsProcessingMultiStepFeedback(feedback_steps, feedback)
        feedback.pushInfo("START")

        self.prepare_parameters(parameters, context)
        feedback.pushInfo(f"Output files are written to: {self.WORKFOLDER}")
        if not self.LOAD_OUTPUT_LAYERS:
            feedback.pushInfo(
                "Output layers are returned to the Processing model but not loaded in the QGIS project."
            )

        thematic, thematic_buffered, self.CRS = thematic_preparation(
            self.LAYER_THEMATIC,
            self.RELEVANT_DISTANCE,
            context,
            feedback,
        )
        if thematic is None:
            raise QgsProcessingException(
                self.invalidSourceError(parameters, self.INPUT_THEMATIC)
            )
        if (
            self.PROCESSOR == Processor.DieussaertGeometryProcessor and
            thematic.geometryType() != Qgis.GeometryType.Polygon
        ):
            raise QgsProcessingException(
                "Dieussaert algorithm can only be used when input geometry is polygon or multipolygon."
            )

        # Load thematic into a shapely_dict:
        dict_thematic = {}
        dict_thematic_properties = {}
        metadata_field_name = self.METADATA_FIELDNAME
        metadata_statuses = []
        id_checker = IdChecker(self.ID_THEME_BRDRQ_FIELDNAME)
        for feature in thematic.getFeatures():
            if feedback.isCanceled():
                return {}

            id_theme = feature.attribute(self.ID_THEME_BRDRQ_FIELDNAME)
            if not id_checker.add(id_theme):
                continue
            dict_thematic[id_theme] = geom_qgis_to_shapely(feature.geometry())
            attributes_dict = {}
            # The actualisation flow expects the thematic identifier to be present
            # in GeoJSON properties.
            attributes_dict[self.ID_THEME_BRDRQ_FIELDNAME] = id_theme
            # Autoupdate only needs metadata for better prediction quality.
            if metadata_field_name:
                # A NULL value becomes None: brdr treats it as "no metadata".
                # JSON text that is encoded twice or Python text is converted.
                value, status = read_metadata_value(
                    feature.attribute(metadata_field_name)
                )
                attributes_dict[metadata_field_name] = value
                metadata_statuses.append(status)
            dict_thematic_properties[id_theme] = attributes_dict
        # Duplicate or empty ids would silently drop features and mix up
        # geometries in the CORRECTION layer.
        id_checker.raise_if_invalid("thematic layer")

        # Aligner IMPLEMENTATION
        log_info = get_log_feedback(
            self.LOG_INFO, feedback, workfolder=self.WORKFOLDER
        )
        if self.LOG_INFO and log_info is not None and hasattr(log_info, "log_path"):
            feedback.pushInfo(f"Extra brdr log written to: {log_info.log_path}")
        # brdr always gets a feedback object, so its warnings (e.g. Z/M values
        # dropped while loading) are collected and shown as one aggregated
        # warning per kind; the extra log (LOG_INFO) stays optional [#364].
        warning_collector = BrdrWarningCollector(log_info)
        try:
            processor = build_processor(
                processor_enum=self.PROCESSOR,
                od_strategy=self.OD_STRATEGY,
                snap_strategy=self.SNAP_STRATEGY,
                multi_as_single_modus=self.MULTI_AS_SINGLE_MODUS,
                correction_distance=self.CORR_DISTANCE,
                threshold_overlap_percentage=self.THRESHOLD_OVERLAP_PERCENTAGE,
                get_processor_by_id_fn=get_processor_by_id,
            )
            aligner = build_aligner(
                feedback=warning_collector,
                crs=self.CRS,
                processor=processor,
                log_metadata=True,
                add_observations=True,
            )
            aligner.load_thematic_data(
                DictLoader(
                    data_dict=dict_thematic, data_dict_properties=dict_thematic_properties
                )
            )
            fc = aligner.thematic_data.to_geojson_dict()

            if metadata_field_name:
                for level, text in metadata_field_messages(
                    aligner,
                    metadata_field_name,
                    metadata_statuses,
                    thematic.fields().names(),
                ):
                    if level == "warning":
                        feedback.pushWarning(text)
                    else:
                        feedback.pushInfo(text)

            feedback.pushInfo("START ACTUALISATION")

            max_predictions, multi_to_best_prediction = get_prediction_strategy_options(
                self.PREDICTION_STRATEGY
            )
            fcs_actualisation = update_featurecollection_to_actual_grb(
                fc,
                id_theme_fieldname=self.ID_THEME_BRDRQ_FIELDNAME,
                base_metadata_field=self.METADATA_FIELDNAME,
                grb_type=self.GRB_TYPE,
                max_distance_for_actualisation=self.RELEVANT_DISTANCE,
                feedback=warning_collector,
                max_predictions=max_predictions,
                full_reference_strategy=self.FULL_REFERENCE_STRATEGY,
                multi_to_best_prediction=multi_to_best_prediction,
                # Threads or sequential: see BRDR_MAX_WORKERS.
                max_workers=BRDR_MAX_WORKERS,
                # brdr >= 0.18 defaults to EPSG:3812 and does not reproject:
                # pass the CRS of the thematic data explicitly.
                crs=self.CRS,
            )
        except QgsProcessingException:
            raise
        except Exception as e:
            raise QgsProcessingException(str(e))
        finally:
            warning_collector.emit(feedback)
        # brdr always returns every thematic feature (also when nothing
        # changed), so the summary comes from the evaluation of the result
        # features [#330]. The output layers are still created: they are
        # declared Processing outputs that models may depend on.
        update_summary = summarize_update_result(fcs_actualisation.get("result"))
        for message in update_summary_messages(update_summary):
            feedback.pushInfo(message)

        # REFERENCE layer: brdr's updater does not return its reference data,
        # so the actual GRB is downloaded again (thematic extent only) [#322].
        try:
            load_grb_reference_layer(
                aligner,
                self.GRB_TYPE,
                self.LAYER_REFERENCE_NAME,
                self.GROUP_LAYER,
                self.WORKFOLDER,
                add_to_project=self.LOAD_OUTPUT_LAYERS,
            )
        except Exception as e:
            feedback.pushWarning(f"Reference layer could not be added: {str(e)}")

        # Add RESULT TO TOC
        result_diff_min = None
        result_diff_plus = None
        result_diff = None
        if "result_diff_min" in fcs_actualisation:
            result_diff_min_type = "result_diff_min"
            geojson_result_diff_min = fcs_actualisation[result_diff_min_type]
            result_diff_min = featurecollection_to_layer(
                self.LAYER_RESULT_DIFF_MIN,
                geojson_result_diff_min,
                result_diff_min_type,
                True,
                self.GROUP_LAYER,
                self.WORKFOLDER,
                add_to_project=self.LOAD_OUTPUT_LAYERS,
            )
        if "result_diff_plus" in fcs_actualisation:
            result_diff_plus_type = "result_diff_plus"
            geojson_result_diff_plus = fcs_actualisation[result_diff_plus_type]
            result_diff_plus = featurecollection_to_layer(
                self.LAYER_RESULT_DIFF_PLUS,
                geojson_result_diff_plus,
                result_diff_plus_type,
                True,
                self.GROUP_LAYER,
                self.WORKFOLDER,
                add_to_project=self.LOAD_OUTPUT_LAYERS,
            )
        if "result_diff" in fcs_actualisation:
            result_diff_type = "result_diff"
            geojson_result_diff = fcs_actualisation[result_diff_type]
            result_diff = featurecollection_to_layer(
                self.LAYER_RESULT_DIFF,
                geojson_result_diff,
                result_diff_type,
                False,
                self.GROUP_LAYER,
                self.WORKFOLDER,
                add_to_project=self.LOAD_OUTPUT_LAYERS,
            )

        # FILTER empty geometries out of diff layers
        # This does not work for points so we do not add filter for point-layers
        remove_empty_features_from_diff_layers([
            result_diff_min,
            result_diff_plus,
            result_diff,
        ])

        result_type = "result"
        geojson_result = fcs_actualisation[result_type]
        result = featurecollection_to_layer(
            self.LAYER_RESULT,
            geojson_result,
            result_type,
            True,
            self.GROUP_LAYER,
            self.WORKFOLDER,
            add_to_project=self.LOAD_OUTPUT_LAYERS,
        )

        feedback.pushInfo("Resulting geometry calculated")
        feedback.pushInfo("END ACTUALISATION")

        warn_if_result_split(result, self.LAYER_RESULT, feedback)

        # brdrq_state and brdrq_original_wkt in RESULT (also without CORRECTION layer)
        try:
            add_state_fields_to_result_layer(
                result,
                thematic,
                self.ID_THEME_BRDRQ_FIELDNAME,
                review_percentage=self.REVIEW_PERCENTAGE,
                per_row=(self.PREDICTION_STRATEGY == PredictionStrategy.ALL),
            )
        except Exception as e:
            feedback.pushWarning(f"problem adding {BRDRQ_STATE_FIELDNAME} to RESULT: {str(e)}")

        correction_layer = None
        if (
            self.GENERATE_CORRECTION_LAYER and
            self.PREDICTION_STRATEGY != PredictionStrategy.ALL
        ):
            feedback.pushInfo("Generating correction layer")
            try:
                correction_layer = generate_correction_layer(thematic, result,id_theme_brdrq_fieldname=self.ID_THEME_BRDRQ_FIELDNAME,workfolder=self.WORKFOLDER, correction_layer_name = "CORRECTION" + self.SUFFIX,review_percentage=self.REVIEW_PERCENTAGE, add_metadata=True, remove_existing=self.LOAD_OUTPUT_LAYERS)
                if self.LOAD_OUTPUT_LAYERS:
                    QgsProject.instance().addMapLayer(correction_layer)
                    set_layer_visibility(correction_layer, True)
                    move_to_group(correction_layer, self.GROUP_LAYER)
            except Exception as e:
                feedback.pushWarning(f"problem generating correction layer: {str(e)}")
        elif not self.GENERATE_CORRECTION_LAYER:
            feedback.pushInfo(
                "No correction layer generated because GENERATE_CORRECTION_LAYER is disabled"
            )
        else:
            feedback.pushInfo(
                "No correction layer generated when predictions with predictionStrategy ALL is activated"
            )

        not_changed_layer = None
        if self.GENERATE_NOT_CHANGED_LAYER:
            try:
                not_changed_layer, n_not_changed, n_thematic = generate_not_changed_layer(
                    thematic,
                    result,
                    self.ID_THEME_BRDRQ_FIELDNAME,
                    "NOT_CHANGED" + self.SUFFIX,
                    self.WORKFOLDER,
                    review_percentage=self.REVIEW_PERCENTAGE,
                    per_row=(self.PREDICTION_STRATEGY == PredictionStrategy.ALL),
                    include_not_evaluated=True,
                    remove_existing=self.LOAD_OUTPUT_LAYERS,
                )
                feedback.pushInfo(not_changed_summary_message(n_not_changed, n_thematic))
                if self.LOAD_OUTPUT_LAYERS:
                    QgsProject.instance().addMapLayer(not_changed_layer)
                    set_layer_visibility(not_changed_layer, False)
                    move_to_group(not_changed_layer, self.GROUP_LAYER)
            except Exception as e:
                feedback.pushWarning(f"problem generating NOT_CHANGED layer: {str(e)}")

        for layer in [result, result_diff, result_diff_plus, result_diff_min, correction_layer, not_changed_layer]:
            if layer is not None:
                layer.reload()
                layer.triggerRepaint()
        feedback.pushInfo("Resulting geometry calculated")
        feedback.setCurrentStep(6)
        if feedback.isCanceled():
            return {}

        feedback.pushInfo("END PROCESSING - Results calculated")
        return {
            "OUTPUT_RESULT": processing_output_value(
                result, self.LOAD_OUTPUT_LAYERS
            ),
            "OUTPUT_RESULT_DIFF": processing_output_value(
                result_diff, self.LOAD_OUTPUT_LAYERS
            ),
            "OUTPUT_RESULT_DIFF_PLUS": processing_output_value(
                result_diff_plus, self.LOAD_OUTPUT_LAYERS
            ),
            "OUTPUT_RESULT_DIFF_MIN": processing_output_value(
                result_diff_min, self.LOAD_OUTPUT_LAYERS
            ),
            "OUTPUT_CORRECTION": processing_output_value(
                correction_layer, self.LOAD_OUTPUT_LAYERS
            ),
            **(
                {
                    "OUTPUT_NOT_CHANGED": processing_output_value(
                        not_changed_layer, self.LOAD_OUTPUT_LAYERS
                    )
                }
                if self.GENERATE_NOT_CHANGED_LAYER
                else {}
            ),
        }

    def _get_output_layer(self, layer_name):
        layers = QgsProject.instance().mapLayersByName(layer_name)
        if layers:
            return layers[0]

        # featurecollection_to_layer splits mixed-geometry collections into
        # separately named layers (for example, ``brdrQ_DIFF_MultiPolygon``).
        # Processing still needs a layer object for its declared output. If
        # there is exactly one split layer, it is the complete output.
        root = QgsProject.instance().layerTreeRoot()
        split_names = {
            child.name()
            for child in root.findLayers()
            if child.name().startswith(layer_name + "_")
        }
        split_layers = [
            layer
            for split_name in sorted(split_names)
            for layer in QgsProject.instance().mapLayersByName(split_name)
        ]
        if len(split_layers) == 1:
            return split_layers[0]
        if split_layers:
            found_names = ", ".join(layer.name() for layer in split_layers)
            raise QgsProcessingException(
                f"Output layer '{layer_name}' was split by geometry type into "
                f"multiple layers ({found_names}); no single processing output "
                "can represent all of them."
            )
        raise QgsProcessingException(
            f"Expected output layer '{layer_name}' was not created and no "
            "geometry-split layer was found."
        )

    def read_default_settings(self):
        """Built-in defaults, overwritten by the settings saved in the
        project or QGIS profile."""
        load_settings(self, self.name(), self.SETTINGS, read_setting)
        sanitize_enum_defaults(
            self,
            [
                ("default_reference", "ENUM_REFERENCE", GRB_TYPES),
                ("default_prediction_strategy", "PREDICTION_STRATEGY", ENUM_PREDICTION_STRATEGY_OPTIONS),
                ("default_full_reference_strategy", "FULL_REFERENCE_STRATEGY", ENUM_FULL_REFERENCE_STRATEGY_OPTIONS),
                ("default_processor", "ENUM_PROCESSOR", ENUM_PROCESSOR_OPTIONS),
                ("default_od_strategy", "ENUM_OD_STRATEGY", ENUM_OD_STRATEGY_OPTIONS),
                ("default_snap_strategy", "ENUM_SNAP_STRATEGY", ENUM_SNAP_STRATEGY_OPTIONS),
            ],
        )

        # Validate defaults
        if not get_valid_layer(self.default_theme_layer):
            self.default_theme_layer = self.params_default_dict[self.INPUT_THEMATIC]

    def write_settings(self):
        save_settings(self, self.name(), self.SETTINGS, write_setting)

    def prepare_parameters(self, parameters, context):
        if "LOG_INFO" not in parameters and "SHOW_LOG_INFO" in parameters:
            # backwards compatibility with the former parameter name
            parameters["LOG_INFO"] = parameters["SHOW_LOG_INFO"]

        # PARAMETER PREPARATION (missing parameters keep their default)
        assign_parameters(self, parameters, self.SETTINGS)

        # Reset run-specific names so repeated runs on the same instance do not
        # keep appending suffixes.
        cls = type(self)
        self.SUFFIX = ""
        self.LAYER_RESULT = cls.LAYER_RESULT
        self.LAYER_RESULT_DIFF = cls.LAYER_RESULT_DIFF
        self.LAYER_RESULT_DIFF_PLUS = cls.LAYER_RESULT_DIFF_PLUS
        self.LAYER_RESULT_DIFF_MIN = cls.LAYER_RESULT_DIFF_MIN
        self.GROUP_LAYER = cls.GROUP_LAYER

        wrkfldr = self.default_workfolder
        if wrkfldr is None or str(wrkfldr) == "" or str(wrkfldr) == "NULL":
            wrkfldr = self.WORKFOLDER
        self.WORKFOLDER = get_workfolder(wrkfldr, name=self.name(), temporary=False)

        self.RELEVANT_DISTANCE = self.default_relevant_distance
        validate_relevant_distance(self.RELEVANT_DISTANCE)

        self.LAYER_THEMATIC, self.CRS = resolve_thematic_layer_and_crs(
            algorithm=self,
            default_theme_layer=self.default_theme_layer,
            parameters=parameters,
            input_thematic=self.INPUT_THEMATIC,
            context=context,
        )
        self.ID_THEME_BRDRQ_FIELDNAME = self.default_theme_layer_id

        self.THRESHOLD_OVERLAP_PERCENTAGE = self.default_threshold_overlap_percentage
        self.REVIEW_PERCENTAGE = self.default_review_percentage
        self.OD_STRATEGY = OpenDomainStrategy[
            ENUM_OD_STRATEGY_OPTIONS[self.default_od_strategy]
        ]
        self.SNAP_STRATEGY = SnapStrategy[
            ENUM_SNAP_STRATEGY_OPTIONS[self.default_snap_strategy]
        ]
        self.PROCESSOR = Processor[ENUM_PROCESSOR_OPTIONS[self.default_processor]]
        self.FULL_REFERENCE_STRATEGY = FullReferenceStrategy[
            ENUM_FULL_REFERENCE_STRATEGY_OPTIONS[self.default_full_reference_strategy]
        ]
        self.PREDICTION_STRATEGY = PredictionStrategy[
            ENUM_PREDICTION_STRATEGY_OPTIONS[self.default_prediction_strategy]
        ]
        self.GENERATE_CORRECTION_LAYER = self.default_generate_correction_layer
        self.LOAD_OUTPUT_LAYERS = self.default_load_output_layers
        self.GENERATE_NOT_CHANGED_LAYER = self.default_generate_not_changed_layer

        ref = grb_label_for_index(self.default_reference)
        self.GRB_TYPE, layer_reference_name, ref_suffix = get_reference_params(
            ref, None, None, self.CRS
        )
        self.LOG_INFO = self.default_extra_logging

        self.METADATA_FIELDNAME = self.default_metadata_field
        if str(self.METADATA_FIELDNAME) == "NULL":
            self.METADATA_FIELDNAME = None

        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        self.SUFFIX = "_" + ref_suffix + "_" + timestamp
        self.SUFFIX = self.SUFFIX.replace(".", "_")
        self.SUFFIX = self.SUFFIX.replace(" ", "_")

        self.LAYER_RESULT = self.LAYER_RESULT + self.SUFFIX
        self.LAYER_RESULT_DIFF = self.LAYER_RESULT_DIFF + self.SUFFIX
        self.LAYER_RESULT_DIFF_PLUS = self.LAYER_RESULT_DIFF_PLUS + self.SUFFIX
        self.LAYER_RESULT_DIFF_MIN = self.LAYER_RESULT_DIFF_MIN + self.SUFFIX
        self.GROUP_LAYER = self.GROUP_LAYER + self.SUFFIX
        self.LAYER_REFERENCE_NAME = layer_reference_name + self.SUFFIX

        # write settings to project/profile
        self.write_settings()
