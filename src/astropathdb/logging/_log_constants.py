"""Constants for the log messages."""

from dataclasses import dataclass


@dataclass
class LOGDEFS:
    """Logging defaults."""

    PACKAGE_NAME = "astropathdb"
    LOGGING_FORMAT = "%(name)s; %(levelname)s: %(message)s; %(asctime)s"


@dataclass
class WARN:
    """warning messages."""

    #
    SAMPLEID_NOT_IN_DATABASE = (
        "sampleid %s does not exist in %s, some methods may not workas expected."
    )
    #
    MYDB_TABLE_NOT_DROPPED = (
        "The MyDB table %s was not dropped: %s. Drop it with a query in the 'MyDB' context."
    )
    #
    CASJOBS_ERROR = (
        r"^In Authentication\.getToken: "
        r"(Authentication token is not defined:|Cannot find (token in )?system token file )"
    )
