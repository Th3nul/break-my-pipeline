import logging

from pipeline.load import run_pipeline
from pipeline.transform import run_transform

logger = logging.getLogger(__name__)


def run():
    logger.info("End-to-end pipeline started")

    run_pipeline()
    result = run_transform()

    logger.info("End-to-end pipeline completed")

    return result


if __name__ == "__main__":
    run()
