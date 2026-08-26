# pylint: skip-file

import argparse
import concurrent.futures
import datetime
import json
import os
import pathlib
import uuid

from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console
from rich.progress import (BarColumn, MofNCompleteColumn, Progress, TextColumn,
                           TimeRemainingColumn)

load_dotenv()
console = Console()


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Generate synthetic clean energy career data with job roles for Neo4j schema"
    )

    parser.add_argument(
        "--api-key",
        default=os.getenv("OPENROUTER_API_KEY"),
        help="OpenRouter API key (default: from OPENROUTER_API_KEY env var)",
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
        help="API base URL (default: from OPENROUTER_BASE_URL env var or https://openrouter.ai/api/v1)",
    )

    parser.add_argument(
        "--model",
        default=os.getenv("MODEL_NAME", "openai/gpt-4.1"),
        help="Model name to use (default: from MODEL_NAME env var or openai/gpt-4o)",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=float(os.getenv("TEMPERATURE", "0.7")),
        help="Temperature setting (default: from TEMPERATURE env var or 0.7)",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=int(os.getenv("MAX_TOKENS", "8192")),
        help="Maximum tokens (default: from MAX_TOKENS env var or 8192)",
    )

    parser.add_argument(
        "--num-requests",
        type=int,
        default=int(os.getenv("NUM_REQUESTS", "1")),
        help="Number of API requests to make (default: from NUM_REQUESTS env var or 1)",
    )

    parser.add_argument(
        "--max-workers",
        type=int,
        default=int(os.getenv("MAX_WORKERS", "5")),
        help="Maximum number of concurrent workers (default: from MAX_WORKERS env var or 5)",
    )

    parser.add_argument(
        "--output-dir",
        default=os.getenv("OUTPUT_DIR", "./data_neo4j_jobs_schema"),
        help="Directory to save output files (default: from OUTPUT_DIR env var or ./data_neo4j_jobs_schema)",
    )

    args = parser.parse_args()

    if not args.api_key:
        raise ValueError(
            "API key must be provided either via --api-key argument or OPENROUTER_API_KEY environment variable"
        )

    return args


def get_system_prompt():
    return """
You are an AI assistant generating synthetic JSON data representing specific job roles and their associated requirements within the clean energy sector.
Your goal is to create data suitable for populating a knowledge graph with nodes for Job Roles, Skills, Qualification Types, and Career Areas.

Generate a JSON list containing 10-15 objects. Each object should represent a specific job role and follow this structure:

[
  {
    "jobRole": {
      "name": "Solar PV Installer", 
      "level": "Entry-Level" 
    },
    "requiredSkills": [
      { "name": "PV System Installation", "type": "Technical", "importance": "Mandatory" },
      { "name": "Working at Heights", "type": "Technical", "importance": "Mandatory" },
      { "name": "Customer Communication", "type": "Soft", "importance": "Desirable" }
    ],
    "typicalQualificationTypes": [ 
      { "name": "Vocational Certificate (Trades)", "level": "Certificate", "field": "Trades" },
      { "name": "Industry Certification (Solar Installation)", "level": "Certification", "field": "Trades" }
    ],
    "careerAreas": [ 
       { "name": "Renewable Energy Generation" },
       { "name": "Solar Energy" }
    ]
  }
]

Instructions:
- Focus on Specific Roles: Each JSON object must define one `jobRole`.
- Logical Connections: Skills listed must be relevant to the `jobRole`. `typicalQualificationTypes` should be plausible routes to acquiring the necessary foundational knowledge/skills for the role. The `careerAreas` should accurately categorize the role.
- Diversity: Generate a wide variety of `jobRole` examples, covering different levels (Entry-Level to Senior/Management), fields (Engineering, IT, Trades, Policy, Finance, Business Development, etc.), and clean energy sectors (Solar, Wind, Battery, Grid, Hydrogen, Geothermal, Efficiency, etc.).
- Qualification Types: Use the generalized `QualificationType` format (name, level, field) rather than specific university degree names (e.g., use "Bachelor's Degree (Engineering)" not "UNSW Bachelor of Electrical Engineering").
- Skill Variety: Include a mix of technical, domain-specific, and soft skills for each role. Aim for 5-10 skills. Add an optional "importance" field.
- Formatting: Output *only* valid JSON as a single list. Do not include any introductory text, explanations, or markdown formatting like ```json ... ```.
"""


def make_single_api_request(request_id, args):
    """Make a single API request and process the response"""
    client = OpenAI(
        base_url=args.base_url,
        api_key=args.api_key,
    )

    system_prompt = get_system_prompt()

    try:
        completion = client.chat.completions.create(
            model=args.model,
            messages=[{"role": "system", "content": system_prompt}],
            temperature=args.temperature,
            max_tokens=args.max_tokens,
        )

        if completion and completion.choices:
            response_text = completion.choices[0].message.content
            if response_text.strip().startswith("```json"):
                response_text = response_text.strip()[7:]
            if response_text.strip().endswith("```"):
                response_text = response_text.strip()[:-3]
            response_text = response_text.strip()

            try:
                json_objects = json.loads(response_text)
                if isinstance(json_objects, list):
                    return {
                        "success": True,
                        "request_id": request_id,
                        "data": json_objects,
                        "count": len(json_objects),
                    }
                else:
                    return {
                        "success": True,
                        "request_id": request_id,
                        "data": [json_objects],
                        "count": 1,
                    }

            except json.JSONDecodeError as e:
                return {
                    "success": False,
                    "request_id": request_id,
                    "error": f"JSON Decode Error: {e}",
                    "response_text": response_text[:500],
                }
        else:
            return {
                "success": False,
                "request_id": request_id,
                "error": "Received empty or unexpected response from API",
            }

    except Exception as e:
        return {
            "success": False,
            "request_id": request_id,
            "error": f"API Error: {str(e)}",
        }


def generate_career_data_parallel(args):
    console.print(
        f"Attempting to generate job role data using model: [bold cyan]{args.model}[/bold cyan]"
    )
    console.print(
        f"Using up to [bold cyan]{args.max_workers}[/bold cyan] concurrent workers"
    )

    max_workers = min(args.max_workers, args.num_requests)

    generated_data = []

    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeRemainingColumn(),
        console=console,
    ) as progress:

        task = progress.add_task(
            "[green]Generating Data Requests...", total=args.num_requests
        )

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_request = {
                executor.submit(make_single_api_request, i + 1, args): i + 1
                for i in range(args.num_requests)
            }

            for future in concurrent.futures.as_completed(future_to_request):
                request_id = future_to_request[future]
                try:
                    result = future.result()
                    if result["success"]:
                        generated_data.extend(result["data"])
                        console.print(
                            f"[green]Successfully parsed {result['count']} objects from request {result['request_id']}.[/green]"
                        )
                    else:
                        console.print(
                            f"\n[bold red]!!! Error in request {result['request_id']}: {result['error']}[/bold red]"
                        )
                        if "response_text" in result:
                            console.print(
                                "[red]--- Faulty Response Text (first 500 chars) ---[/red]"
                            )
                            console.print(result["response_text"])
                            console.print("[red]--- End Faulty Response ---[/red]")
                except Exception as e:
                    console.print(
                        f"\n[bold red]!!! Exception processing request {request_id}: {e}[/bold red]"
                    )

                progress.update(task, advance=1)

    return generated_data


def save_generated_data(generated_data, args):
    pathlib.Path(args.output_dir).mkdir(parents=True, exist_ok=True)

    model_safe_name = args.model.replace("/", "--")
    temperature_str = str(args.temperature).replace(".", "_")
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())[:8]

    output_file = os.path.join(
        args.output_dir,
        f"{model_safe_name}_temp{temperature_str}_max{args.max_tokens}_jobroles_{timestamp}_{unique_id}.json",
    )

    console.print(
        f"\nAttempting to save {len(generated_data)} generated objects to [cyan]{output_file}[/cyan]"
    )

    if not isinstance(generated_data, list):
        console.print(
            "[bold red]Error: generated_data is not a list. Cannot save.[/bold red]"
        )
        return None
    if not generated_data:
        console.print(
            "[yellow]Warning: generated_data list is empty. Saving empty file.[/yellow]"
        )

    try:
        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(generated_data, file, indent=2)
        console.print("[green]Save successful.[/green]")
        return output_file
    except Exception as e:
        console.print(
            f"[bold red]!!! Error saving data to {output_file}: {e}[/bold red]"
        )
        console.print_exception(show_locals=True)
        return None


def main():
    args = parse_arguments()

    job_role_data = generate_career_data_parallel(args)

    console.print(f"\n--- Generation Summary ---")
    console.print(
        f"Total job role objects generated across {args.num_requests} requests: [bold blue]{len(job_role_data)}[/bold blue]"
    )

    if job_role_data:
        output_file = save_generated_data(job_role_data, args)
        if output_file:
            console.print(
                f"\nGenerated clean energy job role JSON saved to: [link=file://{os.path.abspath(output_file)}]{output_file}[/link]"
            )
        else:
            console.print("\n[bold red]Failed to save the generated data.[/bold red]")
    else:
        console.print("\n[yellow]No data was generated or parsed correctly.[/yellow]")


if __name__ == "__main__":
    main()
