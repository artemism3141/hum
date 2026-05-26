from enum import Enum


class SubmissionStatus(str, Enum):
    STARTING = "starting"
    PENDING = "pending"
    CANCELED = "canceled"
    DONE = "done"
    GRADED = "graded"
