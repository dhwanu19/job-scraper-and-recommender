# pylint: skip-file

import argparse
import concurrent.futures
import json
import logging
import os
import threading
import time
from queue import Queue

import neo4j
from neo4j import GraphDatabase
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import (BarColumn, MofNCompleteColumn, Progress, TextColumn,
                           TimeRemainingColumn)

# FIXME: this is bad
NEO4J_URI = "neo4j+s://YOUR_NEO4J_HOST.databases.neo4j.io"
NEO4J_AUTH = ("neo4j", "YOUR_NEO4J_PASSWORD")

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(rich_tracebacks=True, show_path=False)],
)
logger = logging.getLogger("rich")

thread_local = threading.local()


def get_driver():
    if not hasattr(thread_local, "driver"):
        thread_local.driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
    return thread_local.driver


def create_constraints(driver):
    constraints = [
        "CREATE CONSTRAINT jobRoleNameLevel IF NOT EXISTS FOR (n:JobRole) REQUIRE (n.name, n.level) IS UNIQUE;",
        "CREATE CONSTRAINT skillName IF NOT EXISTS FOR (n:Skill) REQUIRE n.name IS UNIQUE;",
        "CREATE CONSTRAINT qualTypeNameLevelField IF NOT EXISTS FOR (n:QualificationType) REQUIRE (n.name, n.level, n.field) IS UNIQUE;",
        "CREATE CONSTRAINT careerAreaName IF NOT EXISTS FOR (n:CareerArea) REQUIRE n.name IS UNIQUE;",
    ]
    logger.info("Applying/Checking constraints...")
    with driver.session() as session:
        for constraint in constraints:
            try:
                session.run(constraint)
            except Exception as e:
                if "already exists" not in str(e).lower():
                    logger.error(
                        f"Failed to apply constraint: {constraint}\nError: {e}"
                    )
    logger.info("Constraints check complete.")


def upload_record_to_neo4j(tx, record):
    job_role = record.get("jobRole", {})
    if not job_role or not job_role.get("name") or not job_role.get("level"):
        logger.warning(
            f"Skipping record due to missing jobRole name or level: {record.get('jobRole',{}).get('name','Unknown')}"
        )
        return

    job_params = {"job_name": job_role["name"], "job_level": job_role["level"]}
    if "description" in job_role:
        job_params["job_description"] = job_role["description"]
        merge_job_cypher = "MERGE (jr:JobRole {name: $job_name, level: $job_level}) SET jr.description = $job_description"
    else:
        merge_job_cypher = "MERGE (jr:JobRole {name: $job_name, level: $job_level})"

    tx.run(merge_job_cypher, job_params)

    required_skills = record.get("requiredSkills", [])
    for skill in required_skills:
        if skill and skill.get("name"):
            skill_params = {
                "job_name": job_role["name"],
                "job_level": job_role["level"],
                "skill_name": skill["name"],
                "skill_type": skill.get("type", "Unknown"),
                "skill_importance": skill.get("importance"),
            }
            cypher = """
            MATCH (jr:JobRole {name: $job_name, level: $job_level}) 
            MERGE (s:Skill {name: $skill_name})
            ON CREATE SET s.type = $skill_type ON MATCH SET s.type = $skill_type 
            MERGE (jr)-[r:REQUIRES_SKILL]->(s)
            WITH r, $skill_importance AS importance WHERE importance IS NOT NULL SET r.importance = importance
            """
            tx.run(cypher, skill_params)
        else:
            logger.warning(
                f"Skipping skill: missing name in job '{job_role.get('name')}'"
            )

    typical_qualifications = record.get("typicalQualificationTypes", [])
    for qual in typical_qualifications:
        if qual and qual.get("name") and qual.get("level") and qual.get("field"):
            qual_params = {
                "job_name": job_role["name"],
                "job_level": job_role["level"],
                "qual_name": qual["name"],
                "qual_level": qual["level"],
                "qual_field": qual["field"],
                "qual_relevance": qual.get("relevance"),
            }
            cypher = """
            MATCH (jr:JobRole {name: $job_name, level: $job_level})
            MERGE (qt:QualificationType {name: $qual_name, level: $qual_level, field: $qual_field})
            MERGE (jr)-[r:TYPICALLY_REQUIRES]->(qt)
            WITH r, $qual_relevance AS relevance WHERE relevance IS NOT NULL SET r.relevance = relevance
            """
            tx.run(cypher, qual_params)
        else:
            logger.warning(
                f"Skipping qual type: missing fields in job '{job_role.get('name')}'"
            )

    career_areas = record.get("careerAreas", [])
    for area in career_areas:
        if area and area.get("name"):
            area_params = {
                "job_name": job_role["name"],
                "job_level": job_role["level"],
                "area_name": area["name"],
            }
            cypher = """
            MATCH (jr:JobRole {name: $job_name, level: $job_level})
            MERGE (ca:CareerArea {name: $area_name})
            MERGE (jr)-[:PART_OF]->(ca)
            """
            tx.run(cypher, area_params)
        else:
            logger.warning(
                f"Skipping career area: missing name in job '{job_role.get('name')}'"
            )


def process_record(record, progress_queue):
    driver = get_driver()

    try:
        with driver.session() as session:
            session.execute_write(upload_record_to_neo4j, record)
        progress_queue.put(("success", None))
    except Exception as e:
        job_name = record.get("jobRole", {}).get("name", "Unknown")
        error_msg = f"Failed to upload record for job: {job_name}. Error: {e}"
        progress_queue.put(("error", error_msg))


def progress_tracker(progress_queue, total_records, progress):
    task = progress.add_task("[cyan]Uploading Records...", total=total_records)
    success_count = 0
    error_count = 0

    while success_count + error_count < total_records:
        result_type, error_msg = progress_queue.get()

        if result_type == "success":
            success_count += 1
        else:
            error_count += 1
            logger.error(error_msg, exc_info=False)

        progress.update(task, completed=success_count + error_count)

    return success_count, error_count


def main(json_file_path, num_threads=10):
    try:
        with open(json_file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            logger.error(f"Error: JSON file {json_file_path} does not contain a list.")
            return
        logger.info(f"Successfully loaded {len(data)} records from {json_file_path}")
    except FileNotFoundError:
        logger.error(f"Error: JSON file not found at {json_file_path}")
        return
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON from {json_file_path}: {e}")
        return
    except Exception as e:
        logger.error(f"An unexpected error occurred loading JSON: {e}")
        return

    if not data:
        logger.info("JSON file is empty. No data to upload.")
        return

    try:
        main_driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
        main_driver.verify_connectivity()
        logger.info("Successfully connected to Neo4j.")

        create_constraints(main_driver)
        main_driver.close()

        progress_queue = Queue()

        total_records = len(data)

        logger.info(f"Starting multithreaded data upload with {num_threads} threads...")

        with Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
        ) as progress:
            tracker_thread = threading.Thread(
                target=progress_tracker, args=(progress_queue, total_records, progress)
            )
            tracker_thread.daemon = True
            tracker_thread.start()

            with concurrent.futures.ThreadPoolExecutor(
                max_workers=num_threads
            ) as executor:
                futures = []
                for record in data:
                    future = executor.submit(process_record, record, progress_queue)
                    futures.append(future)

                concurrent.futures.wait(futures)

            tracker_thread.join(timeout=5.0)

            success_count = sum(1 for f in futures if not f.exception())
            error_count = sum(1 for f in futures if f.exception())

        logger.info("--- Upload Summary ---")
        logger.info(f"Successfully processed records: {success_count}")
        logger.info(f"Failed records: {error_count}")
        logger.info(f"Total records attempted: {total_records}")

    except neo4j.exceptions.AuthError as e:
        logger.error(f"Neo4j Authentication Failed: Check credentials. Error: {e}")
    except neo4j.exceptions.ServiceUnavailable as e:
        logger.error(
            f"Neo4j Service Unavailable: Could not connect to {NEO4J_URI}. Error: {e}"
        )
    except Exception as e:
        logger.error(
            f"An unexpected error occurred during Neo4j interaction: {e}", exc_info=True
        )
    finally:
        for thread in threading.enumerate():
            if hasattr(thread_local, "driver"):
                try:
                    thread_local.driver.close()
                except:
                    pass
        logger.info("Neo4j connections closed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Upload clean energy career JSON data to Neo4j using multithreading."
    )
    parser.add_argument(
        "json_file",
        help="Path to the input JSON file generated by the data generation script.",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=10,
        help="Number of worker threads to use (default: 10)",
    )

    args = parser.parse_args()

    if not os.path.exists(args.json_file):
        logger.error(f"Error: Input JSON file not found: {args.json_file}")
    else:
        main(args.json_file, args.threads)
