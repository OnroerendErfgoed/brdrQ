# -*- coding: utf-8 -*-

"""
***************************************************************************
*   name: brdrQ - Autocorrectborders
*   author: Karel Dieussaert
*   Docs, history and Code- repo: https://github.com/OnroerendErfgoed/brdrQ/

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

from brdr.be.be import BeCadastralParcelLoader
from brdr.be.grb.enums import GRBType
from brdr.be.grb.loader import GRBFiscalParcelLoader, GRBActualLoader
from brdr.enums import (
    OpenDomainStrategy,
    SnapStrategy,
    AlignerResultType,
    FullReferenceStrategy,
    PredictionStrategy,
)
from brdr.geometry_utils import safe_unary_union
from brdr.loader import DictLoader
from brdr.nl.enums import BRKType
from brdr.nl.loader import BRKLoader
from brdr.osm.loader import OSMLoader
from qgis import processing
from qgis.PyQt.QtCore import QCoreApplication
from qgis.core import Qgis
from qgis.core import QgsFeatureRequest
from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingException
from qgis.core import QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterFile
from qgis.core import QgsProcessingParameterNumber
from qgis.core import QgsProject
from qgis.core import QgsStyle

from .brdrq_help import apply_parameter_help, concept_links_html
from .brdrq_algorithm_common import (
    reference_widget_wrapper_metadata,
    BATCH_SIZE_PREDICTIONS,
    BATCH_SIZE_SINGLE,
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
    prediction_distances,
    validate_relevant_distance,
    processing_output_value,
    resolve_thematic_layer_and_crs,
    results_to_geojson,
    run_in_batches,
    sanitize_enum_defaults,
)
from .brdrq_utils import (
    attributes_to_python,
    ENUM_REFERENCE_OPTIONS,
    reference_label_for_index,
    ENUM_OD_STRATEGY_OPTIONS,
    ENUM_SNAP_STRATEGY_OPTIONS,
    ADPF_VERSIONS,
    geom_qgis_to_shapely,
    featurecollection_to_layer,
    warn_if_result_split,
    get_workfolder,
    thematic_preparation,
    get_reference_params,
    PREFIX_LOCAL_LAYER,
    DICT_ADPF_VERSIONS,
    move_to_group,
    OSM_TYPES,
    DICT_OSM_TYPES,
    ENUM_FULL_REFERENCE_STRATEGY_OPTIONS,
    ENUM_PREDICTION_STRATEGY_OPTIONS,
    get_processor_by_id,
    Processor,
    ENUM_PROCESSOR_OPTIONS,
    refresh_reference_options,
    read_setting,
    write_setting,
    get_valid_layer,
    generate_correction_layer,
    generate_not_changed_layer,
    not_changed_summary_message,
    add_state_fields_to_result_layer,
    BRDRQ_STATE_FIELDNAME,
    set_layer_visibility,
    remove_empty_features_from_diff_layers,
    NL_TYPES,
    DICT_NL_TYPES,
    BE_TYPES,
)



class AutocorrectBordersProcessingAlgorithm(QgsProcessingAlgorithm):
    """
    This script searches for overlap relevance between thematic borders and reference
    borders, and creates a resulting border based on the overlapping areas that are
    relevant.
    """

    # Constants used to refer to parameters and outputs. They will be
    # used when calling the algorithm from another algorithm, or when
    # calling from the QGIS console.

    # THEMATIC PARAMETERS
    INPUT_THEMATIC = "INPUT_THEMATIC"  # reference to the combobox for choosing the thematic input layer
    ID_THEME_BRDRQ_FIELDNAME = (
        ""  # parameters that holds the fieldname of the unique theme id
    )
    LAYER_THEMATIC = None  # reference to the thematic input QgisVectorLayer

    # REFERENCE PARAMETERS
    INPUT_REFERENCE = "INPUT_REFERENCE"  # reference to the combobox for choosing the reference input layer
    LAYER_REFERENCE = None  # reference to the local reference QgisVectorLayer
    LAYER_REFERENCE_NAME = (
        "LAYER_REFERENCE_NAME"  # Name of the local referencelayer in the TOC
    )
    ID_REFERENCE_BRDRQ_FIELDNAME = None  # field that holds the fieldname of the unique reference id,defaults to CAPAKEY
    SELECTED_REFERENCE = None  # parameter that holds the chosen reference layer (0 means that a local reference layer is used)

    # ENUM for choosing the OD-strategy

    # LAYER parameters
    PREFIX = "brdrQ"  # prefix used for all layers and group layers
    SUFFIX = ""  # parameter for composing a suffix for the layers
    GROUP_LAYER = PREFIX  # parameter for group layer
    GROUP_LAYER_ACTUAL = (
        PREFIX + "_ACTUAL"
    )  # parameter for group layer when calculating an actualisation to actual GRB
    LAYER_RESULT = "RESULT"  # parameter that holds the TOC layername of the result
    LAYER_RESULT_DIFF = (
        "DIFF"  # parameter that holds the TOC layername of the resulting diff
    )
    LAYER_RESULT_DIFF_PLUS = (
        "DIFF_PLUS"  # parameter that holds the TOC layername of the resulting diff_plus
    )
    LAYER_RESULT_DIFF_MIN = (
        "DIFF_MIN"  # parameter that holds the TOC layername of the resulting diff_min
    )

    LAYER_NOT_CHANGED = "NOT_CHANGED"  # TOC layername of the optional not_changed layer
    LAYER_CORRECTION = (
        "CORRECTION"  # parameter that holds the TOC layername of the correction_layer
    )
    LAYER_RELEVANT_INTERSECTION = "RLVNT_ISECT"  # parameter that holds the TOC layername of the relevant intersection
    LAYER_RELEVANT_DIFFERENCE = "RLVNT_DIFF"  # parameter that holds the TOC layername of the relevant difference

    LAYER_RESULT_ACTUAL = "RESULT_ACTUAL"  # parameter that holds the TOC layername of the actualised result
    LAYER_RESULT_ACTUAL_DIFF = "RESULT_ACTUAL_DIFF"  # parameter that holds the TOC layername of the actualised resulting diff

    # ALIGNER parameters
    OD_STRATEGY = None  # default OD_STRATEGY for the aligner,updated by user-choice
    SNAP_STRATEGY = None
    FULL_REFERENCE_STRATEGY = None
    PREDICTION_STRATEGY = None
    PROCESSOR = None
    THRESHOLD_OVERLAP_PERCENTAGE = None  # default THRESHOLD_OVERLAP_PERCENTAGE for the aligner,updated by user-choice
    REVIEW_PERCENTAGE = None  # default - features that changes more than this % wil be moved to review lisr
    RELEVANT_DISTANCE = None  # RELEVANT_DISTANCE for the aligner
    # CHECKBOXs
    SHOW_INTERMEDIATE_LAYERS = None
    ADD_METADATA = None
    ATTRIBUTES = None
    PREDICTIONS = None
    GENERATE_CORRECTION_LAYER = None
    LOAD_OUTPUT_LAYERS = None
    GENERATE_NOT_CHANGED_LAYER = None
    PROCESS_IN_BATCHES = None
    LOG_INFO = None
    WORKFOLDER = None

    # OTHER non UI parameters
    MULTI_AS_SINGLE_MODUS = True  # default MULTI_AS_SINGLE_MODUS for the aligner
    CORR_DISTANCE = 0.01  # default CORR_DISTANCE for the aligner
    CRS = "EPSG:31370"  # default CRS for the aligner,updated by CRS of thematic inputlayer
    MAX_AREA_FOR_DOWNLOADING_REFERENCE = 550000000  # maximum area of the unioned Thematic input to use on-the fly downloading reference layers. (Default number based on the biggest municipality BBOX of Flanders)

    # Every setting of this algorithm, described once: attribute, processing
    # parameter, saved-settings key, built-in default (see SettingSpec).
    SETTINGS = (
        SettingSpec("default_theme_layer", "INPUT_THEMATIC", "theme_layer", "themelayer"),
        SettingSpec("default_theme_layer_id", "COMBOBOX_ID_THEME", "default_theme_layer_id", "id"),
        SettingSpec("default_reference", "ENUM_REFERENCE", "default_reference", 0),
        SettingSpec("default_reference_layer", "INPUT_REFERENCE", "default_reference_layer", None),
        SettingSpec("default_reference_layer_id", "COMBOBOX_ID_REFERENCE", "default_reference_layer_id", None),
        SettingSpec("default_relevant_distance", "RELEVANT_DISTANCE", "relevant_distance", 3, cast=float),
        SettingSpec("default_predictions", "PREDICTIONS", "default_predictions", 0),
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
        SettingSpec("default_process_in_batches", "PROCESS_IN_BATCHES", "default_process_in_batches", False),
        SettingSpec("default_add_metadata", "ADD_METADATA", "default_add_metadata", False),
        SettingSpec("default_add_attributes", "ADD_ATTRIBUTES", "default_add_attributes", False),
        SettingSpec("default_intermediate_layers", "SHOW_INTERMEDIATE_LAYERS", "default_intermediate_layers", False),
        SettingSpec("default_extra_logging", "LOG_INFO", "default_extra_logging", False),
        SettingSpec("default_generate_not_changed_layer", "GENERATE_NOT_CHANGED_LAYER", "default_generate_not_changed_layer", False),
    )

    def flags(self):
        return super().flags() | QgsProcessingAlgorithm.Flag.FlagNoThreading

    @staticmethod
    def tr(string):
        """
        Returns a translatable string with the self.tr() function.
        """
        return QCoreApplication.translate(__class__.__name__, string)

    def createInstance(self):
        return AutocorrectBordersProcessingAlgorithm()

    def name(self):
        """
        Returns the algorithm name, used for identifying the algorithm. This
        string should be fixed for the algorithm, and must not be localised.
        The name should be unique within each provider. Names should contain
        lowercase alphanumeric characters only and no spaces or other
        formatting characters.
        """
        return "brdrqautocorrectborders"

    def displayName(self):
        """
        Returns the translated algorithm name, which should be used for any
        user-visible display of the algorithm name.
        """
        return self.tr("brdrQ - AutoCorrectBorders")

    def group(self):
        """
        Returns the name of the group this algorithm belongs to. This string
        should be localised.
        """
        return self.tr("brdrQ - Generic")

    def groupId(self):
        """
        Returns the unique ID of the group this algorithm belongs to. This
        string should be fixed for the algorithm, and must not be localised.
        The group id should be unique within each provider. Group id should
        contain lowercase alphanumeric characters only and no spaces or other
        formatting characters.
        """
        return "brdrq_generic"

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
                "Aligns the borders of the features of a thematic layer to a reference: "
                "a reference source that is downloaded on the fly (GRB, OSM, ...) or a "
                "layer of your own project (LOCREF). Differences within the relevant "
                "distance are seen as drawing inaccuracy and are moved onto the "
                "reference; larger differences are kept."
            )
            + "</p><p><b>"
            + self.tr("Outputs")
            + "</b><br>"
            + self.tr(
                "RESULT: the aligned layer. DIFF: what changed (DIFF_PLUS added, DIFF_MIN "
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
                "Use predictions for difficult features or when the quality matters more "
                "than the time: the result is calculated for a range of distances and "
                "only stable results are kept. Without predictions one result is "
                "calculated at the relevant distance (fast)."
            )
            + "</p><p><b>"
            + self.tr("More information")
            + "</b></p>"
            + concept_links_html(
                ["relevant_distance", "reference", "predictions", "output_layers"]
            )
            + "<p><a href='https://onroerenderfgoed.github.io/brdrQ/autocorrectborders.html'>"
            + "https://onroerenderfgoed.github.io/brdrQ/autocorrectborders.html</a></p>"
        )

    def helpUrl(self):
        """
        Returns a localised short helper string for the algorithm. This string
        should provide a basic description about what the algorithm does and the
        parameters and outputs associated with it.
        """
        return self.tr(
            "https://onroerenderfgoed.github.io/brdrQ/autocorrectborders.html"
        )

    # def checkParameterValues(self, parameters, context):
    #     """
    #     Validates all parameters. If a value is invalid (like a 'ghost layer'
    #     from settings), it falls back to the defined default value.
    #     """
    #     # Iterate through all parameter definitions for this algorithm
    #     for param_def in self.parameterDefinitions():
    #         param_name = param_def.name()
    #         value = parameters.get(param_name)
    #         # checkNextValueIsAcceptable is the Python API method to verify
    #         # if the current value is valid for this specific parameter type
    #         if not param_def.checkValueIsAcceptable(value, context):
    #             # The value is invalid (e.g., missing layer, out-of-bounds enum, etc.)
    #             # Reset the value to the default defined in initAlgorithm
    #             parameters[param_name] = self.params_default_dict[param_name]
    #
    #     # After replacing invalid values, call the superclass validation
    #     return super().checkParameterValues(parameters, context)

    def initAlgorithm(self, config=None):
        """
        Here we define the inputs and output of the algorithm, along
        with some other properties.
        """
        refresh_reference_options(use_remote=True)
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
            description='<br><b>REFERENCE DATA</b><br><i style="color: gray;">Choose the reference data. You can choose for on-the-fly download of prepared reference-data OR a local reference layer (LOCREF)</i><br><br>Reference',
            options=ENUM_REFERENCE_OPTIONS,
            default_value=self.default_reference,
            # The option list stays full and positional (stored indexes); the dialog
            # only offers the sources that are enabled in the brdrQ Settings.
            metadata=reference_widget_wrapper_metadata(),
        )
        add_feature_source_parameter(
            algorithm=self,
            name=self.INPUT_REFERENCE,
            description='<br>Local reference layer<br><i style="color: gray;">If LOCREF, Choose reference layer. Otherwise this will be ignored.</i>',
            geometry_types=[QgsProcessing.SourceType.TypeVectorAnyGeometry],
            default_value=self.default_reference_layer,
            optional=True,
        )
        add_field_parameter(
            algorithm=self,
            name="COMBOBOX_ID_REFERENCE",
            description='<br>Reference ID (unique!)<br><i style="color: gray;">If LOCREF, Choose unique Reference ID for reference layer. Otherwise this will be ignored.</i>',
            default_value=self.default_reference_layer_id,
            parent_layer_parameter_name=self.INPUT_REFERENCE,
            optional=True,
        )
        add_number_parameter(
            algorithm=self,
            name="RELEVANT_DISTANCE",
            description='<br><b>RELEVANT DISTANCE (units: meter)</b><br><i style="color: gray;">This distance in meters determines what the max amount of change will be allowed when aligning your data</i><br><br>Relevant distance (m)',
            number_type=QgsProcessingParameterNumber.Type.Double,
            default_value=self.default_relevant_distance,
            min_value=0,
        )
        add_standard_result_outputs(
            algorithm=self,
            layer_result=self.LAYER_RESULT,
            layer_result_diff=self.LAYER_RESULT_DIFF,
            layer_result_diff_plus=self.LAYER_RESULT_DIFF_PLUS,
            layer_result_diff_min=self.LAYER_RESULT_DIFF_MIN,
            layer_correction=self.LAYER_CORRECTION,
            layer_not_changed=self.LAYER_NOT_CHANGED,
        )
        # advanced parameters

        add_enum_parameter(
            algorithm=self,
            name="PREDICTIONS",
            description='<br><b>PREDICTION SETTINGS</b><br><i style="color: gray;">Predictions uses a range of relevant distances to predict the best alignment. This results in better alignment results, but (!) increases (!) processing time</i><br><br>Use predictions',
            options=["NO_PREDICTIONS", "PREDICTIONS"],
            default_value=self.default_predictions,
            advanced=True,
        )
        add_enum_parameter(
            algorithm=self,
            name="PREDICTION_STRATEGY",
            description='<br>Prediction Strategy<br><i style="color: gray;">When using Predictions, the prediction strategy determines which predictions are returned in the output: All predictions, only the BEST prediction, or the ORIGINAL if there are multiple predictions</i>',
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
            description='<br>Threshold overlap percentage (%)<br><i style="color: gray;">In the exceptional case that the algorithm cannot determine if a reference feature is relevant, this fallback-parameter is used to determine to include/exclude a reference based on overlap-percentage</i>',
            number_type=QgsProcessingParameterNumber.Type.Integer,
            default_value=self.default_threshold_overlap_percentage,
            min_value=0,
            max_value=100,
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
            name="PROCESS_IN_BATCHES",
            description="Process features in batches",
            help_text=(
                "Splits the thematic features into batches (50 features without "
                "predictions, 5 with predictions), updates progress between "
                "batches, and checks for cancellation between batches. Disable "
                "to process all features in one brdr call."
            ),
            default_value=self.default_process_in_batches,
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
            name="ADD_METADATA",
            description="Add METADATA to output",
            default_value=self.default_add_metadata,
            advanced=True,
        )
        add_boolean_parameter(
            algorithm=self,
            name="ADD_ATTRIBUTES",
            description="Add ATTRIBUTES to output",
            default_value=self.default_add_attributes,
            advanced=True,
        )
        add_boolean_parameter(
            algorithm=self,
            name="SHOW_INTERMEDIATE_LAYERS",
            description="Show Intermediate processing results (if provided by processor)",
            default_value=self.default_intermediate_layers,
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
                "geometry."
            ),
            default_value=self.default_generate_not_changed_layer,
            advanced=True,
        )

        apply_parameter_help(self)

    def processAlgorithm(self, parameters, context, feedback):
        """
        Here is where the processing itself takes place.
        """
        feedback_steps = 6
        feedback = QgsProcessingMultiStepFeedback(feedback_steps, feedback)
        feedback.pushInfo("START")
        feedback.setCurrentStep(1)
        self.prepare_parameters(parameters, context)
        feedback.pushInfo(f"Output files are written to: {self.WORKFOLDER}")
        if not self.LOAD_OUTPUT_LAYERS:
            feedback.pushInfo(
                "Output layers are returned to the Processing model but not loaded in the QGIS project."
            )
        thematic, thematic_buffered, self.CRS = thematic_preparation(
            self.LAYER_THEMATIC, self.RELEVANT_DISTANCE, context, feedback
        )
        if thematic is None:
            raise QgsProcessingException(self.invalidSourceError(parameters, self.INPUT_THEMATIC))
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
        id_checker = IdChecker(self.ID_THEME_BRDRQ_FIELDNAME)
        features = thematic.getFeatures()
        for current, feature in enumerate(features):
            feature_geom = feature.geometry()
            if feedback.isCanceled():
                return {}
            id_theme = feature.attribute(self.ID_THEME_BRDRQ_FIELDNAME)
            if not id_checker.add(id_theme):
                continue
            dict_thematic[id_theme] = geom_qgis_to_shapely(feature_geom)
            if self.ATTRIBUTES:
                dict_thematic_properties[id_theme] = attributes_to_python(feature)
        # Duplicate or empty ids would silently drop features and mix up
        # geometries in the CORRECTION layer.
        id_checker.raise_if_invalid("thematic layer")
        area = safe_unary_union(list(dict_thematic.values())).area
        feedback.pushInfo("Unioned Area of thematic zone: " + str(area))

        if (
            self.SELECTED_REFERENCE != 0 and
            area > self.MAX_AREA_FOR_DOWNLOADING_REFERENCE
        ):
            raise QgsProcessingException(
                "The area of all unioned thematic geometries is bigger than threshold (" +
                str(self.MAX_AREA_FOR_DOWNLOADING_REFERENCE) +
                " m²) to use the on-the-fly downloads: " +
                str(area) +
                "(m² unioned thematic area) " +
                "Please make use of a local REFERENCELAYER (for performance reasons)"
            )
        feedback.pushInfo("1) PREPROCESSING - Thematic layer fixed")
        feedback.setCurrentStep(2)
        if feedback.isCanceled():
            return {}

        # REFERENCE PREPARATION
        if self.SELECTED_REFERENCE == 0:
            reference = self._reference_preparation(
                thematic_buffered, context, feedback, parameters
            )
            if (
                self.PROCESSOR == Processor.DieussaertGeometryProcessor and
                reference.geometryType() != Qgis.GeometryType.Polygon
            ):
                raise QgsProcessingException(
                    "Dieussaert algorithm can only be used when input geometry is polygon or multipolygon."
                )

            # Load reference into a shapely_dict:
            dict_reference = {}
            reference_id_checker = IdChecker(self.ID_REFERENCE_BRDRQ_FIELDNAME)
            features = reference.getFeatures()
            for current, feature in enumerate(features):
                if feedback.isCanceled():
                    return {}
                id_reference = feature.attribute(self.ID_REFERENCE_BRDRQ_FIELDNAME)
                if not reference_id_checker.add(id_reference):
                    continue
                dict_reference[id_reference] = geom_qgis_to_shapely(feature.geometry())
            for problem in reference_id_checker.problems():
                feedback.pushWarning(
                    f"Reference ID '{self.ID_REFERENCE_BRDRQ_FIELDNAME}': {problem}. "
                    "These reference features are skipped; choose a unique reference ID."
                )
        feedback.pushInfo("2) PREPROCESSING - Reference layer fixed")
        feedback.setCurrentStep(3)
        if feedback.isCanceled():
            return {}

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
                log_metadata=self.ADD_METADATA,
                add_observations=self.ADD_METADATA if self.PREDICTIONS else True,
            )

            feedback.pushInfo("Load thematic data")
            aligner.load_thematic_data(DictLoader(dict_thematic, dict_thematic_properties))
            aligner.name_thematic_id = self.ID_THEME_BRDRQ_FIELDNAME

            feedback.pushInfo("Load reference data")
            if self.SELECTED_REFERENCE == 0:
                aligner.load_reference_data(DictLoader(dict_reference))
                # aligner.reference_data.id_fieldname = self.ID_REFERENCE_FIELDNAME
                aligner.reference_data.source = {
                    "source": PREFIX_LOCAL_LAYER + "_" + self.LAYER_REFERENCE_NAME,
                    "version_date": "unknown",
                }
            elif self.SELECTED_REFERENCE in ADPF_VERSIONS:
                year = DICT_ADPF_VERSIONS[self.SELECTED_REFERENCE]
                try:
                    aligner.load_reference_data(
                        GRBFiscalParcelLoader(year=str(year), aligner=aligner, partition=1000)
                    )
                except Exception as e:
                    raise QgsProcessingException(
                        f"Administrative fiscal parcels (ADPF) {year} are not available or could not be loaded: {str(e)}"
                    )
            elif self.SELECTED_REFERENCE in OSM_TYPES:
                tags = DICT_OSM_TYPES[self.SELECTED_REFERENCE]
                aligner.load_reference_data(OSMLoader(osm_tags=tags, aligner=aligner))
            elif self.SELECTED_REFERENCE in BE_TYPES:
                try:
                    aligner.load_reference_data(BeCadastralParcelLoader(partition=1000, aligner=aligner))
                except Exception as e:
                    raise QgsProcessingException(e)
            elif self.SELECTED_REFERENCE in NL_TYPES:
                try:
                    brk_type = BRKType[DICT_NL_TYPES[self.SELECTED_REFERENCE]]
                    aligner.load_reference_data(BRKLoader(brk_type=brk_type, partition=1000, aligner=aligner))
                except Exception as e:
                    raise QgsProcessingException(e)
            else:
                aligner.load_reference_data(
                    GRBActualLoader(
                        grb_type=GRBType(self.SELECTED_REFERENCE.value),
                        partition=1000,
                        aligner=aligner,
                    )
                )
            feedback.setCurrentStep(4)
            feedback.pushInfo("START PROCESSING")
            feedback.pushInfo(
                "calculation for relevant distance (m): " +
                str(self.RELEVANT_DISTANCE) +
                " - Predictions: " +
                str(self.PREDICTIONS)
            )
            thematic_ids = list(aligner.thematic_data.features.keys())
            if not self.PREDICTIONS:
                relevant_distances = [self.RELEVANT_DISTANCE]
                aligner_result = run_in_batches(
                    lambda ids: aligner.predict(
                        relevant_distances=relevant_distances,
                        thematic_ids=ids,
                    ),
                    thematic_ids,
                    feedback,
                    BATCH_SIZE_SINGLE,
                    process_in_batches=self.PROCESS_IN_BATCHES,
                )
                fcs = results_to_geojson(
                    aligner_result,
                    aligner,
                    result_type=AlignerResultType.PROCESSRESULTS,
                    add_metadata=self.ADD_METADATA,
                    add_original_attributes=self.ATTRIBUTES,
                )
            else:
                # 0 up to and including the requested relevant distance.
                relevant_distances = prediction_distances(self.RELEVANT_DISTANCE)

                max_predictions, multi_to_best_prediction = (
                    get_prediction_strategy_options(self.PREDICTION_STRATEGY)
                )

                aligner_result = run_in_batches(
                    lambda ids: aligner.evaluate(
                        relevant_distances=relevant_distances,
                        thematic_ids=ids,
                        max_predictions=max_predictions,
                        multi_to_best_prediction=multi_to_best_prediction,
                        full_reference_strategy=self.FULL_REFERENCE_STRATEGY,
                    ),
                    thematic_ids,
                    feedback,
                    BATCH_SIZE_PREDICTIONS,
                    process_in_batches=self.PROCESS_IN_BATCHES,
                )
                fcs = results_to_geojson(
                    aligner_result,
                    aligner,
                    result_type=AlignerResultType.EVALUATED_PREDICTIONS,
                    add_metadata=self.ADD_METADATA,
                    add_original_attributes=self.ATTRIBUTES,
                )
        except QgsProcessingException:
            raise
        except Exception as e:
            raise QgsProcessingException(str(e))
        finally:
            warning_collector.emit(feedback)
        if "result" not in fcs:
            feedback.pushInfo("No results found")
            feedback.pushInfo("END")

            return {}

        feedback.pushInfo("END PROCESSING")

        # write results to output-layers
        feedback.setCurrentStep(5)
        feedback.pushInfo("WRITING RESULTS")

        # MAKE TEMPORARY LAYERS
        if self.SELECTED_REFERENCE != 0:
            reference_geojson = aligner.reference_data.to_geojson_dict()
            featurecollection_to_layer(
                self.LAYER_REFERENCE_NAME,
                reference_geojson,
                "reference",
                True,
                self.GROUP_LAYER,
                self.WORKFOLDER,
                add_to_project=self.LOAD_OUTPUT_LAYERS,
            )

        if self.SHOW_INTERMEDIATE_LAYERS:
            if "result_relevant_intersection" in fcs.keys():
                featurecollection_to_layer(
                    self.LAYER_RELEVANT_INTERSECTION,
                    fcs["result_relevant_intersection"],
                    QgsStyle.defaultStyle().symbol("gradient green fill"),
                    False,
                    self.GROUP_LAYER,
                    self.WORKFOLDER,
                    add_to_project=self.LOAD_OUTPUT_LAYERS,
                )
            if "result_relevant_diff" in fcs.keys():
                featurecollection_to_layer(
                    self.LAYER_RELEVANT_DIFFERENCE,
                    fcs["result_relevant_diff"],
                    QgsStyle.defaultStyle().symbol("gradient red fill"),
                    False,
                    self.GROUP_LAYER,
                    self.WORKFOLDER,
                    add_to_project=self.LOAD_OUTPUT_LAYERS,
                )
        result_diff_type = "result_diff"
        geojson_result_diff = fcs[result_diff_type]
        result_diff = featurecollection_to_layer(
            self.LAYER_RESULT_DIFF,
            geojson_result_diff,
            result_diff_type,
            False,
            self.GROUP_LAYER,
            self.WORKFOLDER,
            add_to_project=self.LOAD_OUTPUT_LAYERS,
        )
        result_diff_plus_type = "result_diff_plus"
        geojson_result_diff_plus = fcs[result_diff_plus_type]
        result_diff_plus = featurecollection_to_layer(
            self.LAYER_RESULT_DIFF_PLUS,
            geojson_result_diff_plus,
            result_diff_plus_type,
            False,
            self.GROUP_LAYER,
            self.WORKFOLDER,
            add_to_project=self.LOAD_OUTPUT_LAYERS,
        )
        result_diff_min_type = "result_diff_min"
        geojson_result_diff_min = fcs[result_diff_min_type]
        result_diff_min = featurecollection_to_layer(
            self.LAYER_RESULT_DIFF_MIN,
            geojson_result_diff_min,
            result_diff_min_type,
            False,
            self.GROUP_LAYER,
            self.WORKFOLDER,
            add_to_project=self.LOAD_OUTPUT_LAYERS,
        )
        result_type = "result"
        geojson_result = fcs[result_type]
        result = featurecollection_to_layer(
            self.LAYER_RESULT,
            geojson_result,
            result_type,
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

        warn_if_result_split(result, self.LAYER_RESULT, feedback)

        # brdrq_state and brdrq_original_wkt in RESULT (also without CORRECTION layer)
        try:
            add_state_fields_to_result_layer(
                result,
                thematic,
                self.ID_THEME_BRDRQ_FIELDNAME,
                review_percentage=self.REVIEW_PERCENTAGE,
                per_row=(self.PREDICTIONS and self.PREDICTION_STRATEGY == PredictionStrategy.ALL),
            )
        except Exception as e:
            feedback.pushWarning(f"problem adding {BRDRQ_STATE_FIELDNAME} to RESULT: {str(e)}")

        correction_layer = None
        if (
            self.GENERATE_CORRECTION_LAYER and
            (not self.PREDICTIONS or self.PREDICTION_STRATEGY != PredictionStrategy.ALL)
        ):
            feedback.pushInfo("Generating correction layer")
            try:
                correction_layer = generate_correction_layer(thematic, result,id_theme_brdrq_fieldname=self.ID_THEME_BRDRQ_FIELDNAME,workfolder=self.WORKFOLDER, correction_layer_name = "CORRECTION" + self.SUFFIX,review_percentage=self.REVIEW_PERCENTAGE, add_metadata=self.ADD_METADATA, remove_existing=self.LOAD_OUTPUT_LAYERS)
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
                    per_row=(self.PREDICTIONS and self.PREDICTION_STRATEGY == PredictionStrategy.ALL),
                    include_not_evaluated=False,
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
        if feedback.isCanceled():
            return {}
        feedback.pushInfo("END: RESULTS CALCULATED")
        # feedback.setCurrentStep(6) #removed so the script will end before 100%-progressbar is reached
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
        if not layers:
            raise QgsProcessingException(
                f"Expected output layer '{layer_name}' was not created."
            )
        return layers[0]

    def _reference_preparation(self, thematic_buffered, context, feedback, parameters):
        outputs = {}
        context.setInvalidGeometryCheck(QgsFeatureRequest.InvalidGeometryCheck.GeometryNoCheck)
        outputs[self.INPUT_REFERENCE + "_extract"] = processing.run(
            "native:extractbylocation",
            {
                "INPUT": parameters[self.INPUT_REFERENCE],
                "PREDICATE": [0],
                "INTERSECT": thematic_buffered,
                "OUTPUT": "TEMPORARY_OUTPUT",
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )
        reference = context.getMapLayer(
            outputs[self.INPUT_REFERENCE + "_extract"]["OUTPUT"]
        )
        feedback.pushInfo("Reference extraction finished")
        outputs[self.INPUT_REFERENCE + "_fixed"] = processing.run(
            "native:fixgeometries",
            {
                "INPUT": reference,
                "METHOD": 1,
                "OUTPUT": QgsProcessing.TEMPORARY_OUTPUT,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )
        reference = context.getMapLayer(
            outputs[self.INPUT_REFERENCE + "_fixed"]["OUTPUT"]
        )
        feedback.pushInfo("Reference repair finished")
        outputs[self.INPUT_REFERENCE + "_dropMZ"] = processing.run(
            "native:dropmzvalues",
            {
                "INPUT": reference,
                "DROP_M_VALUES": True,
                "DROP_Z_VALUES": True,
                "OUTPUT": "TEMPORARY_OUTPUT",
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )
        reference = context.getMapLayer(
            outputs[self.INPUT_REFERENCE + "_dropMZ"]["OUTPUT"]
        )
        feedback.pushInfo("Reference dropMZ finished")
        if reference is None:
            raise QgsProcessingException(
                self.invalidSourceError(parameters, self.INPUT_REFERENCE)
            )
        reference_crs = reference.crs().authid()
        if self.CRS and reference_crs and reference_crs != self.CRS:
            # brdr calculates in the CRS of the thematic layer: a reference in
            # another CRS would silently give wrong results.
            feedback.pushInfo(
                f"Reference layer is reprojected from {reference_crs} to {self.CRS}"
            )
            outputs[self.INPUT_REFERENCE + "_reprojected"] = processing.run(
                "native:reprojectlayer",
                {
                    "INPUT": reference,
                    "TARGET_CRS": self.CRS,
                    "OUTPUT": "TEMPORARY_OUTPUT",
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )
            reference = context.getMapLayer(
                outputs[self.INPUT_REFERENCE + "_reprojected"]["OUTPUT"]
            )
        return reference

    def read_default_settings(self):
        """Built-in defaults, overwritten by the settings saved in the
        project or QGIS profile."""
        load_settings(self, self.name(), self.SETTINGS, read_setting)
        sanitize_enum_defaults(
            self,
            [
                ("default_reference", "ENUM_REFERENCE", ENUM_REFERENCE_OPTIONS),
                ("default_predictions", "PREDICTIONS", ["NO_PREDICTIONS", "PREDICTIONS"]),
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
        if not get_valid_layer(self.default_reference_layer):
            self.default_reference_layer = self.params_default_dict[
                self.INPUT_REFERENCE
            ]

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
        self.GROUP_LAYER = cls.GROUP_LAYER
        self.GROUP_LAYER_ACTUAL = cls.GROUP_LAYER_ACTUAL
        self.LAYER_RESULT = cls.LAYER_RESULT
        self.LAYER_RESULT_DIFF = cls.LAYER_RESULT_DIFF
        self.LAYER_RESULT_DIFF_PLUS = cls.LAYER_RESULT_DIFF_PLUS
        self.LAYER_RESULT_DIFF_MIN = cls.LAYER_RESULT_DIFF_MIN
        self.LAYER_RELEVANT_INTERSECTION = cls.LAYER_RELEVANT_INTERSECTION
        self.LAYER_RELEVANT_DIFFERENCE = cls.LAYER_RELEVANT_DIFFERENCE
        self.LAYER_REFERENCE_NAME = cls.LAYER_REFERENCE_NAME

        # WORKFOLDER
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
        self.ADD_METADATA = self.default_add_metadata
        self.ATTRIBUTES = self.default_add_attributes
        self.SHOW_INTERMEDIATE_LAYERS = self.default_intermediate_layers
        self.PROCESS_IN_BATCHES = self.default_process_in_batches
        self.GENERATE_CORRECTION_LAYER = self.default_generate_correction_layer
        self.LOAD_OUTPUT_LAYERS = self.default_load_output_layers
        self.GENERATE_NOT_CHANGED_LAYER = self.default_generate_not_changed_layer
        if self.default_predictions:
            self.PREDICTIONS = True  # 1 means PREDICTION
        else:
            self.PREDICTIONS = False  # 0 means NO_PREDICTION

        self.LOG_INFO = self.default_extra_logging

        # REFERENCE
        ref = reference_label_for_index(self.default_reference)

        if self.default_reference_layer is None or self.default_reference_layer == -1:
            self.LAYER_REFERENCE = None
            self.ID_REFERENCE_BRDRQ_FIELDNAME = None
            self.default_reference_layer = None
            self.default_reference_layer_id = None
        else:
            self.LAYER_REFERENCE = self.parameterAsVectorLayer(
                parameters, self.INPUT_REFERENCE, context
            )
            self.ID_REFERENCE_BRDRQ_FIELDNAME = self.default_reference_layer_id
        # Set the referenceparameters
        self.SELECTED_REFERENCE, self.LAYER_REFERENCE_NAME, ref_suffix = (
            get_reference_params(
                ref, self.LAYER_REFERENCE, self.ID_REFERENCE_BRDRQ_FIELDNAME, self.CRS
            )
        )
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        self.SUFFIX = (
            "_DIST_" + str(self.RELEVANT_DISTANCE) + "_" + ref_suffix + "_" + timestamp
        )
        self.SUFFIX = self.SUFFIX.replace(".", "_")
        self.SUFFIX = self.SUFFIX.replace(" ", "_")
        if self.PREDICTIONS:
            self.SUFFIX = self.SUFFIX + "_PREDICTIONS"
        self.LAYER_RELEVANT_INTERSECTION = (
            self.LAYER_RELEVANT_INTERSECTION + self.SUFFIX
        )
        self.LAYER_RELEVANT_DIFFERENCE = self.LAYER_RELEVANT_DIFFERENCE + self.SUFFIX
        self.LAYER_RESULT = self.LAYER_RESULT + self.SUFFIX
        self.LAYER_RESULT_DIFF = self.LAYER_RESULT_DIFF + self.SUFFIX
        self.LAYER_RESULT_DIFF_PLUS = self.LAYER_RESULT_DIFF_PLUS + self.SUFFIX
        self.LAYER_RESULT_DIFF_MIN = self.LAYER_RESULT_DIFF_MIN + self.SUFFIX
        self.GROUP_LAYER = self.GROUP_LAYER + self.SUFFIX
        self.GROUP_LAYER_ACTUAL = self.GROUP_LAYER_ACTUAL + self.SUFFIX
        self.LAYER_REFERENCE_NAME = self.LAYER_REFERENCE_NAME + self.SUFFIX

        # write settings to project/profile
        self.write_settings()
