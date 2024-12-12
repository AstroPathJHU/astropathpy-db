"""Constants for the log messages"""


class LOGDEFS:  # pylint: disable=too-few-public-methods
    """Logging defaults"""

    PACKAGE_NAME = "astropathdb"
    LOGGING_FORMAT = "%(name)s; %(levelname)s: %(message)s; %(asctime)s"


class EXCEPT:  # pylint: disable=too-few-public-methods
    """Error messages"""

    STD_ASTROPATHDB_ERROR = "database: %s"
    STD_ASTROPATHDB_SAMPLE_ERROR = "database: %s, sampleid: %s"
    STD_ASTROPATHDB_IMAGE_ERROR = "database: %s, sampleid: %s, level: %s"

    #
    CREDS_FILE_NOT_FOUND = "".join(
        ("[credential_filename] added but file does not exist: %s",)
    )
    INVALID_CREDS_INPUT = " ".join(
        (
            "credentials file not attached to package, please use",
            "input a username AND password or input a credential_filename",
            "to attach to AstroPath database. Database will not be attached.",
        )
    )
    #
    DATABASE_NOT_INIT = "database %s not defined cannot load db sesssion"
    #
    CREDS_FILE_NOT_FOUND = "".join(
        ("sampleid %s does not exist in %s, some methods may not work",)
    )
    #
    NO_VALID_TILES = "No valid tiles for sample and level in the database."
    #
    NO_VALID_TILES_IN_RANGE = "No valid tiles in range x: %s y: %s"
    #
    IMG_DF_EMPTY = " ".join(
        (
            "Image dataframe is empty, check the image query and that",
            "the image data exists for the sample and level in the",
            "databasec context.",
        )
    )
    #
    SPECIFY_IMAGE_KEY = " ".join(
        (
            "More than one image key found for sample.",
            "Please specify an image_key.",
        )
    )
    #
    INVALID_PHENOTYPE_FILTER = " ".join(
        (
            "Only one of 'val'/'ptype', or 'phenotype' should be",
            "specified. If using the 'phenotype' string use the 'phenotype'",
            "key. \nOtherwise use 'val' or 'ptype'. filter applied: %s",
        )
    )
    #
    INVALID_PTYPE_FILTER = " ".join(
        (
            "Both 'val' and 'ptype' were supplied to the filter,",
            "but they do not match. Either one key should be indicated",
            "or they should match. Filter applied: %s",
        )
    )
    #
    INVALID_CELL_FILTER = "An invalid cell filter was passed %s"
    INVALID_CELL_FILTER_2 = "Valid cell filters are %s"
    #
    INVALID_ANNOTATION_FILTER = "An invalid annotation filter was passed %s"
    INVALID_ANNOTATION_FILTER_2 = "Valid annotation filters are %s"


class WARN:  # pylint: disable=too-few-public-methods
    """warning messages"""

    #
    SAMPLEID_NOT_IN_DATABASE = " ".join(
        (
            "sampleid %s does not exist in %s, some methods may not work",
            "as expected.",
        )
    )
    #
