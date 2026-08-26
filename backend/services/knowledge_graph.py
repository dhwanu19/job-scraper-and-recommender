import logging
import os
import re
from typing import Any, Dict, List

from neo4j import GraphDatabase, exceptions

URI = os.getenv("NEO4J_URI", "neo4j+s://YOUR_NEO4J_HOST.databases.neo4j.io")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
AUTH = (NEO4J_USER, NEO4J_PASSWORD)

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
class KnowledgeGraphService:
    def __init__(self):
        try:
            self.driver = GraphDatabase.driver(URI, auth=AUTH, connection_timeout=15)
            self.driver.verify_connectivity()
            logger.info("Neo4j driver initialized and connected.")
        except exceptions.AuthError as e:
            logger.error(f"Neo4j Authentication Failed: {e}. Check credentials.")
            raise
        except exceptions.ServiceUnavailable as e:
            logger.error(
                f"Neo4j Service Unavailable: Could not connect to {URI}. Error: {e}"
            )
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Neo4j driver: {e}")
            raise

    def close(self):
        if hasattr(self, "driver") and self.driver:
            self.driver.close()
            logger.info("Neo4j driver closed.")

    def _normalize_key(self, text: str) -> str:
        if not text:
            return ""
        text = text.lower()
        text = re.sub(r"['']s$", "", text)
        text = re.sub(r"s$", "", text)
        text = re.sub(r"[^a-z0-9]+", "", text)
        return text

    def _deduplicate_results(self, results: list[dict], key_field: str) -> list[dict]:
        seen_keys = set()
        unique_results = []
        for item in results:
            if key_field in item and item[key_field] is not None:
                normalized_key = self._normalize_key(item[key_field])
                if normalized_key not in seen_keys:
                    seen_keys.add(normalized_key)
                    unique_results.append(item)
        return unique_results

    def _execute_read_query(
        self, query: str, parameters: Dict[str, Any], operation_desc: str
    ) -> List[Dict[str, Any]]:
        results = []
        try:
            with self.driver.session(database="neo4j") as session:

                def _work(tx, p):
                    result = tx.run(query, p)
                    return [dict(record) for record in result]

                results = session.execute_read(_work, parameters)
                logger.info(
                    f"Successfully executed '{operation_desc}'. Found {len(results)} results."
                )
        except exceptions.ClientError as e:
            if "Unable to find index" in str(e) or "NoSuchIndexException" in str(e):
                logger.error(
                    f"Full-text index not found for operation '{operation_desc}'. Please create it."
                )
            else:
                logger.error(
                    f"Client error during '{operation_desc}': {e}\nQuery: {query}\nParams: {parameters}"
                )
            return []
        except exceptions.ServiceUnavailable as e:
            logger.error(f"Neo4j service unavailable during '{operation_desc}': {e}")
            return []
        except Exception as e:
            logger.error(
                f"Unexpected error during '{operation_desc}': {e}\nQuery: {query}\nParams: {parameters}"
            )
            return []
        return results

    def search_roles_by_skill(
        self, skill_search_term: str, threshold: float = 0.7, limit: int = 10
    ) -> List[Dict[str, Any]]:
        query = """
        CALL db.index.fulltext.queryNodes("skillNameIndex", $search_term + "~") YIELD node AS s, score
        WHERE score >= $threshold
        MATCH (jr:JobRole)-[r:REQUIRES_SKILL]->(s)
        WITH jr, max(score) AS max_score, collect(DISTINCT s.name) AS matched_skills
        RETURN jr.name AS role_name,
               jr.level AS role_level,
               round(max_score, 2) AS relevance_score,
               matched_skills
        ORDER BY relevance_score DESC, role_level, role_name
        LIMIT $limit
        """
        parameters = {
            "search_term": skill_search_term,
            "threshold": threshold,
            "limit": limit,
        }
        return self._execute_read_query(
            query, parameters, f"fuzzy search roles by skill '{skill_search_term}'"
        )

    def search_skills_by_role(
        self,
        role_search_term: str,
        threshold: float = 0.7,
        unique_skills: bool = True,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        query = """
        CALL db.index.fulltext.queryNodes("jobRoleNameIndex", $search_term + "~") YIELD node AS jr, score
        WHERE score >= $threshold
        MATCH (jr)-[r:REQUIRES_SKILL]->(s:Skill)
        RETURN jr.name as matched_role_name,
               jr.level as matched_role_level,
               round(score, 2) as relevance_score,
               s.name AS skill_name,
               s.type AS skill_type,
               r.importance AS importance
        ORDER BY relevance_score DESC, matched_role_name,
                 CASE r.importance WHEN 'Mandatory' THEN 1 WHEN 'Desirable' THEN 2 ELSE 3 END,
                 skill_name
        LIMIT CASE WHEN $unique_skills THEN $limit * 3 ELSE $limit END
        """
        parameters = {
            "search_term": role_search_term,
            "threshold": threshold,
            "limit": limit,
            "unique_skills": unique_skills,
        }
        operation_desc = f"fuzzy search skills by role '{role_search_term}'"
        results = self._execute_read_query(query, parameters, operation_desc)

        if unique_skills and results:
            unique_results_detail = self._deduplicate_results(results, "skill_name")
            final_results = [
                {"skill_name": item["skill_name"], "skill_type": item.get("skill_type")}
                for item in unique_results_detail[:limit]
            ]
            logger.info(
                f"Deduplicated results for '{operation_desc}'. Found {len(final_results)} unique skills."
            )
            return final_results
        else:
            return results[:limit]

    def search_qualifications_by_role(
        self,
        role_search_term: str,
        threshold: float = 0.7,
        unique_quals: bool = True,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        query = """
        CALL db.index.fulltext.queryNodes("jobRoleNameIndex", $search_term + "~") YIELD node AS jr, score
        WHERE score >= $threshold
        MATCH (jr)-[:TYPICALLY_REQUIRES]->(qt:QualificationType)
        RETURN jr.name as matched_role_name,
               jr.level as matched_role_level,
               round(score, 2) as relevance_score,
               qt.name AS qual_name,
               qt.level AS qual_level,
               qt.field AS qual_field
        ORDER BY relevance_score DESC, matched_role_name, qt.level, qt.name
        LIMIT CASE WHEN $unique_quals THEN $limit * 3 ELSE $limit END
        """
        parameters = {
            "search_term": role_search_term,
            "threshold": threshold,
            "limit": limit,
            "unique_quals": unique_quals,
        }
        operation_desc = f"fuzzy search qualifications by role '{role_search_term}'"
        results = self._execute_read_query(query, parameters, operation_desc)

        if unique_quals and results:
            unique_results_detail = self._deduplicate_results(results, "qual_name")
            final_results = [
                {
                    "qual_name": item["qual_name"],
                    "qual_level": item.get("qual_level"),
                    "qual_field": item.get("qual_field"),
                }
                for item in unique_results_detail[:limit]
            ]
            logger.info(
                f"Deduplicated results for '{operation_desc}'. Found {len(final_results)} unique qualifications."
            )
            return final_results
        else:
            return results[:limit]

    def search_roles_by_qualification(
        self, qual_search_term: str, threshold: float = 0.7, limit: int = 10
    ) -> List[Dict[str, Any]]:
        query = """
        CALL db.index.fulltext.queryNodes("qualificationTypeNameIndex", $search_term) YIELD node AS qt, score
        WHERE score >= $threshold
        MATCH (jr:JobRole)-[:TYPICALLY_REQUIRES]->(qt)
        RETURN jr.name AS role_name,
            jr.level AS role_level,
            round(score, 2) AS relevance_score,
            qt.name AS matched_qualification_name,
            qt.level AS matched_qualification_level,
            qt.field AS matched_qualification_field
        ORDER BY relevance_score DESC, role_level, role_name
        LIMIT $limit * 3
        """
        parameters = {
            "search_term": f'"{qual_search_term}"',
            "threshold": threshold,
            "limit": limit,
        }
        operation_desc = f"fuzzy search roles by qualification '{qual_search_term}'"
        results = self._execute_read_query(query, parameters, operation_desc)

        if results:
            deduped = self._deduplicate_results(results, key_field="role_name")
            return deduped[:limit]
        else:
            return []

    def search_roles_by_area(
        self, area_search_term: str, threshold: float = 0.7, limit: int = 10
    ) -> List[Dict[str, Any]]:
        query = """
        CALL db.index.fulltext.queryNodes("careerAreaNameIndex", $search_term + "~") YIELD node AS ca, score
        WHERE score >= $threshold
        MATCH (jr:JobRole)-[:PART_OF]->(ca)
        WITH jr, max(score) AS max_score, collect(DISTINCT ca.name) AS matched_areas
        RETURN jr.name AS role_name,
               jr.level AS role_level,
               round(max_score, 2) AS relevance_score,
               matched_areas
        ORDER BY relevance_score DESC, role_level, role_name
        LIMIT $limit
        """
        parameters = {
            "search_term": area_search_term,
            "threshold": threshold,
            "limit": limit,
        }
        return self._execute_read_query(
            query, parameters, f"fuzzy search roles by area '{area_search_term}'"
        )

    def find_skill_gap(
        self, current_role_search: str, target_role_search: str, threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        query = """
        CALL db.index.fulltext.queryNodes("jobRoleNameIndex", $target_search + "~") YIELD node AS target_jr, score AS target_score
        WHERE target_score >= $threshold
        WITH target_jr, target_score
        ORDER BY target_score DESC
        LIMIT 1
        CALL db.index.fulltext.queryNodes("jobRoleNameIndex", $current_search + "~") YIELD node AS current_jr, score AS current_score
        WHERE current_score >= $threshold
        WITH target_jr, target_score, current_jr, current_score
        ORDER BY current_score DESC
        LIMIT 1
        MATCH (target_jr)-[r:REQUIRES_SKILL]->(target_skill:Skill)
        WHERE NOT EXISTS {
          (current_jr)-[:REQUIRES_SKILL]->(target_skill)
        }
        RETURN current_jr.name AS matched_current_role,
               round(current_score, 2) AS current_relevance_score,
               target_jr.name AS matched_target_role,
               round(target_score, 2) AS target_relevance_score,
               target_skill.name AS skill_name, 
               target_skill.type AS skill_type, 
               r.importance AS target_importance
        ORDER BY CASE r.importance WHEN 'Mandatory' THEN 1 WHEN 'Desirable' THEN 2 ELSE 3 END, skill_name
        """
        parameters = {
            "current_search": current_role_search,
            "target_search": target_role_search,
            "threshold": threshold,
        }
        return self._execute_read_query(
            query,
            parameters,
            f"find skill gap from '{current_role_search}' to '{target_role_search}'",
        )

    def search_qualifications_by_skill(
        self,
        skill_search_term: str,
        threshold: float = 0.7,
        unique_quals: bool = True,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        query = """
        CALL db.index.fulltext.queryNodes("skillNameIndex", $search_term + "~") YIELD node AS s, score
        WHERE score >= $threshold
        MATCH (s)<-[:REQUIRES_SKILL]-(:JobRole)-[:TYPICALLY_REQUIRES]->(qt:QualificationType)
        RETURN DISTINCT qt.name AS qual_name, 
                      qt.level AS qual_level, 
                      qt.field AS qual_field,
                      s.name AS matched_skill_name, 
                      round(score, 2) as relevance_score
        ORDER BY relevance_score DESC, matched_skill_name, qt.level, qt.name
        LIMIT CASE WHEN $unique_quals THEN $limit * 3 ELSE $limit END
        """
        parameters = {
            "search_term": skill_search_term,
            "threshold": threshold,
            "limit": limit,
            "unique_quals": unique_quals,
        }
        operation_desc = f"fuzzy search qualifications by skill '{skill_search_term}'"
        results = self._execute_read_query(query, parameters, operation_desc)

        if unique_quals and results:
            unique_results_detail = self._deduplicate_results(results, "qual_name")
            final_results = [
                {
                    "qual_name": item["qual_name"],
                    "qual_level": item.get("qual_level"),
                    "qual_field": item.get("qual_field"),
                }
                for item in unique_results_detail[:limit]
            ]
            logger.info(
                f"Deduplicated results for '{operation_desc}'. Found {len(final_results)} unique qualifications."
            )
            return final_results
        else:
            final_results = []
            seen_combos = set()
            for item in results:
                combo = (item["qual_name"], item["matched_skill_name"])
                if combo not in seen_combos:
                    final_results.append(item)
                    seen_combos.add(combo)
            return final_results[:limit]

    def search_related_skills(
        self,
        skill_search_term: str,
        threshold: float = 0.7,
        unique_skills: bool = True,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        query = """
        CALL db.index.fulltext.queryNodes("skillNameIndex", $search_term + "~") YIELD node AS s1, score
        WHERE score >= $threshold
        MATCH (s1)<-[:REQUIRES_SKILL]-(:JobRole)-[:REQUIRES_SKILL]->(s2:Skill)
        WHERE s1 <> s2 
        WITH DISTINCT s1, score, s2 
        RETURN s1.name as matched_skill_name, 
               round(score, 2) as relevance_score,
               s2.name AS related_skill_name, 
               s2.type AS related_skill_type
        ORDER BY relevance_score DESC, matched_skill_name, related_skill_name 
        LIMIT CASE WHEN $unique_skills THEN $limit * 3 ELSE $limit END
        """
        parameters = {
            "search_term": skill_search_term,
            "threshold": threshold,
            "limit": limit,
            "unique_skills": unique_skills,
        }
        operation_desc = f"fuzzy search related skills for '{skill_search_term}'"
        results = self._execute_read_query(query, parameters, operation_desc)

        if unique_skills and results:
            unique_results_detail = self._deduplicate_results(
                results, "related_skill_name"
            )
            final_results = [
                {
                    "related_skill_name": item["related_skill_name"],
                    "related_skill_type": item.get("related_skill_type"),
                }
                for item in unique_results_detail[:limit]
            ]
            logger.info(
                f"Deduplicated results for '{operation_desc}'. Found {len(final_results)} unique related skills."
            )
            return final_results
        else:
            final_results = []
            seen_combos = set()
            for item in results:
                combo = (item["matched_skill_name"], item["related_skill_name"])
                if combo not in seen_combos:
                    final_results.append(item)
                    seen_combos.add(combo)
            return final_results[:limit]
