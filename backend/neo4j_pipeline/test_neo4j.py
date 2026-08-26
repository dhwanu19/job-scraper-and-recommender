# pylint: skip-file

import logging
import re

import neo4j
from rich.console import Console
from rich.pretty import pprint

NEO4J_URI = "neo4j+s://YOUR_NEO4J_HOST.databases.neo4j.io"
NEO4J_AUTH = ("neo4j", "YOUR_NEO4J_PASSWORD")

logging.basicConfig(
    level=logging.WARNING, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
console = Console()


def _normalize_key(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"['’]s$", "", text)
    text = re.sub(r"s$", "", text)
    text = re.sub(r"[^a-z0-9]+", "", text)
    return text


def _deduplicate_results(results: list[dict], key_field: str) -> list[dict]:
    seen_keys = set()
    unique_results = []
    for item in results:
        if key_field in item:
            normalized_key = _normalize_key(item[key_field])
            if normalized_key not in seen_keys:
                seen_keys.add(normalized_key)
                unique_results.append(item)
        else:
            unique_results.append(item)
    return unique_results


def find_roles_by_fuzzy_skill(
    driver: neo4j.Driver,
    skill_search_term: str,
    threshold: float = 0.7,
    unique_roles: bool = True,
    limit: int = 10,
) -> list[dict]:
    if unique_roles:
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
    else:
        query = """
        CALL db.index.fulltext.queryNodes("skillNameIndex", $search_term + "~") YIELD node AS s, score
        WHERE score >= $threshold
        MATCH (jr:JobRole)-[r:REQUIRES_SKILL]->(s)
        RETURN jr.name AS role_name, 
               jr.level AS role_level, 
               r.importance AS importance,
               s.name AS matched_skill_name,
               round(score, 2) AS relevance_score
        ORDER BY relevance_score DESC, role_level, role_name
        LIMIT $limit
        """
    params = {"search_term": skill_search_term, "threshold": threshold, "limit": limit}

    def _work(tx, p):
        result = tx.run(query, p)
        return [dict(record) for record in result]

    with driver.session() as session:
        try:
            results = session.execute_read(_work, params)
            return results
        except Exception as e:
            logger.error(
                f"Error fuzzy querying roles by skill '{skill_search_term}': {e}"
            )
            return []


def find_skills_for_fuzzy_role(
    driver: neo4j.Driver,
    role_search_term: str,
    threshold: float = 0.7,
    unique_skills: bool = True,
    limit: int = 10,
) -> list[dict]:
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
    // Fetch more initially if unique=True, deduplicate later in Python
    LIMIT CASE WHEN $unique_skills THEN $limit * 3 ELSE $limit END 
    """
    params = {
        "search_term": role_search_term,
        "threshold": threshold,
        "limit": limit,
        "unique_skills": unique_skills,
    }

    def _work(tx, p):
        result = tx.run(query, p)
        return [dict(record) for record in result]

    with driver.session() as session:
        try:
            results = session.execute_read(_work, params)
            if unique_skills:
                unique_results = _deduplicate_results(results, "skill_name")
                return [
                    {
                        "skill_name": item["skill_name"],
                        "skill_type": item.get("skill_type"),
                    }
                    for item in unique_results[:limit]
                ]
            else:
                return results
        except Exception as e:
            logger.error(
                f"Error fuzzy querying skills for role '{role_search_term}': {e}"
            )
            return []


def find_qualifications_for_fuzzy_role(
    driver: neo4j.Driver,
    role_search_term: str,
    threshold: float = 0.7,
    unique_quals: bool = True,
    limit: int = 10,
) -> list[dict]:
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
    params = {
        "search_term": role_search_term,
        "threshold": threshold,
        "limit": limit,
        "unique_quals": unique_quals,
    }

    def _work(tx, p):
        result = tx.run(query, p)
        return [dict(record) for record in result]

    with driver.session() as session:
        try:
            results = session.execute_read(_work, params)
            if unique_quals:
                unique_results = _deduplicate_results(results, "qual_name")
                return [
                    {
                        "qual_name": item["qual_name"],
                        "qual_level": item.get("qual_level"),
                        "qual_field": item.get("qual_field"),
                    }
                    for item in unique_results[:limit]
                ]
            else:
                return results
        except Exception as e:
            logger.error(
                f"Error fuzzy querying qualifications for role '{role_search_term}': {e}"
            )
            return []


def find_roles_in_fuzzy_area(
    driver: neo4j.Driver,
    area_search_term: str,
    threshold: float = 0.7,
    unique_roles: bool = True,
    limit: int = 10,
) -> list[dict]:
    if unique_roles:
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
    else:
        query = """
        CALL db.index.fulltext.queryNodes("careerAreaNameIndex", $search_term + "~") YIELD node AS ca, score
        WHERE score >= $threshold
        MATCH (jr:JobRole)-[:PART_OF]->(ca)
        RETURN jr.name AS role_name, 
               jr.level AS role_level,
               ca.name AS matched_area_name,
               round(score, 2) AS relevance_score
        ORDER BY relevance_score DESC, role_level, role_name
        LIMIT $limit 
        """
    params = {"search_term": area_search_term, "threshold": threshold, "limit": limit}

    def _work(tx, p):
        result = tx.run(query, p)
        return [dict(record) for record in result]

    with driver.session() as session:
        try:
            results = session.execute_read(_work, params)
            return results
        except Exception as e:
            logger.error(
                f"Error fuzzy querying roles in area '{area_search_term}': {e}"
            )
            return []


def find_skill_gap_fuzzy(
    driver: neo4j.Driver,
    current_role_search: str,
    target_role_search: str,
    threshold: float = 0.7,
) -> list[dict]:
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
    params = {
        "current_search": current_role_search,
        "target_search": target_role_search,
        "threshold": threshold,
    }

    def _work(tx, p):
        result = tx.run(query, p)
        return [dict(record) for record in result]

    with driver.session() as session:
        try:
            return session.execute_read(_work, params)
        except Exception as e:
            logger.error(
                f"Error fuzzy querying skill gap from '{current_role_search}' to '{target_role_search}': {e}"
            )
            return []


def find_qualifications_for_fuzzy_skill(
    driver: neo4j.Driver,
    skill_search_term: str,
    threshold: float = 0.7,
    unique_quals: bool = True,
    limit: int = 10,
) -> list[dict]:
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
    params = {
        "search_term": skill_search_term,
        "threshold": threshold,
        "limit": limit,
        "unique_quals": unique_quals,
    }

    def _work(tx, p):
        result = tx.run(query, p)
        return [dict(record) for record in result]

    with driver.session() as session:
        try:
            results = session.execute_read(_work, params)
            if unique_quals:
                unique_results = _deduplicate_results(results, "qual_name")
                return [
                    {
                        "qual_name": item["qual_name"],
                        "qual_level": item.get("qual_level"),
                        "qual_field": item.get("qual_field"),
                    }
                    for item in unique_results[:limit]
                ]
            else:
                final_results = []
                seen_combos = set()
                for item in results:
                    combo = (item["qual_name"], item["matched_skill_name"])
                    if combo not in seen_combos:
                        final_results.append(item)
                        seen_combos.add(combo)
                return final_results[:limit]
        except Exception as e:
            logger.error(
                f"Error fuzzy querying qualifications for skill '{skill_search_term}': {e}"
            )
            return []


def find_related_fuzzy_skills(
    driver: neo4j.Driver,
    skill_search_term: str,
    threshold: float = 0.7,
    unique_skills: bool = True,
    limit: int = 10,
) -> list[dict]:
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
    params = {
        "search_term": skill_search_term,
        "threshold": threshold,
        "limit": limit,
        "unique_skills": unique_skills,
    }

    def _work(tx, p):
        result = tx.run(query, p)
        return [dict(record) for record in result]

    with driver.session() as session:
        try:
            results = session.execute_read(_work, params)
            if unique_skills:
                unique_results = _deduplicate_results(results, "related_skill_name")
                return [
                    {
                        "related_skill_name": item["related_skill_name"],
                        "related_skill_type": item.get("related_skill_type"),
                    }
                    for item in unique_results[:limit]
                ]
            else:
                final_results = []
                seen_combos = set()
                for item in results:
                    combo = (item["matched_skill_name"], item["related_skill_name"])
                    if combo not in seen_combos:
                        final_results.append(item)
                        seen_combos.add(combo)
                return final_results[:limit]
        except Exception as e:
            logger.error(
                f"Error fuzzy querying related skills for '{skill_search_term}': {e}"
            )
            return []


if __name__ == "__main__":
    neo4j_driver = None
    try:
        neo4j_driver = neo4j.GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
        neo4j_driver.verify_connectivity()
        console.print("[bold green]Successfully connected to Neo4j.[/bold green]")

        console.print(
            "\n--- Finding Roles by Fuzzy Skill (Unique Roles, Limit 5): [bold cyan]data analys[/bold cyan] ---"
        )
        roles_unique = find_roles_by_fuzzy_skill(
            neo4j_driver, "data analys", unique_roles=True, limit=5
        )
        pprint(roles_unique, expand_all=True)

        # console.print("\n--- Finding Skills for Fuzzy Role (Unique Skills, Default Limit): [bold cyan]policy analyst[/bold cyan] ---")
        # skills_unique = find_skills_for_fuzzy_role(neo4j_driver, "policy analyst", unique_skills=True)
        # pprint(skills_unique, expand_all=True)

        # console.print("\n--- Finding Qualifications for Fuzzy Role (Unique Quals): [bold cyan]bachelor computer[/bold cyan] ---")
        # quals_unique = find_qualifications_for_fuzzy_role(neo4j_driver, "bachelor computer", unique_quals=True, limit=15)
        # pprint(quals_unique, expand_all=True)

        # console.print("\n--- Finding Qualifications for Fuzzy Role (All Matches): [bold cyan]software[/bold cyan] ---")
        # quals_all = find_qualifications_for_fuzzy_role(neo4j_driver, "software", unique_quals=True, limit=30)
        # pprint(quals_all, expand_all=True)

        # console.print("\n--- Finding Roles in Fuzzy Area (Unique Roles, Default Limit): [bold cyan]smart grid[/bold cyan] ---")
        # roles_area_unique = find_roles_in_fuzzy_area(neo4j_driver, "smart grid", unique_roles=True)
        # pprint(roles_area_unique, expand_all=True)

        # console.print("\n--- Finding Skill Gap Fuzzy (Best Matches): [bold cyan]electical fitter -> grid engineer[/bold cyan] ---")
        # gap = find_skill_gap_fuzzy(neo4j_driver, "electical fitter", "grid engineer")
        # pprint(gap, expand_all=True)

        # console.print("\n--- Finding Qualifications for Fuzzy Skill (Unique Quals, Limit 5): [bold cyan]managment[/bold cyan] ---")
        # quals_skill_unique = find_qualifications_for_fuzzy_skill(neo4j_driver, "managment", unique_quals=True, limit=5)
        # pprint(quals_skill_unique, expand_all=True)

        # console.print("\n--- Finding Related Fuzzy Skills (Unique Skills, Default Limit): [bold cyan]pyhton[/bold cyan] ---")
        # related_unique = find_related_fuzzy_skills(neo4j_driver, "pyhton", unique_skills=True)
        # pprint(related_unique, expand_all=True)

    except neo4j.exceptions.AuthError as e:
        console.print(
            f"[bold red]Neo4j Authentication Failed: Check credentials. Error: {e}[/bold red]"
        )
    except neo4j.exceptions.ServiceUnavailable as e:
        console.print(
            f"[bold red]Neo4j Service Unavailable: Could not connect to {NEO4J_URI}. Error: {e}[/bold red]"
        )
    except Exception as e:
        console.print(f"[bold red]An unexpected error occurred: {e}[/bold red]")
        console.print_exception(show_locals=True)
    finally:
        if neo4j_driver:
            neo4j_driver.close()
            console.print("\n[dim]Neo4j connection closed.[/dim]")
