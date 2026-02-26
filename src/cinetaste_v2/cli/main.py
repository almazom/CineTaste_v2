"""
CineTaste v2 CLI Entry Point

Command-line interface for cinema recommendations.

Colony Values:
- Simplicity (10%): Clean, intuitive CLI
- Graceful degradation (6%): Handle errors gracefully
"""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from cinetaste_v2 import __version__


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog="cinetaste",
        description="CineTaste - Personalized cinema recommendations",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # Global options
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output",
    )
    parser.add_argument(
        "--config", "-c",
        type=str,
        default="config/settings.yaml",
        help="Path to configuration file",
    )

    # Subcommands
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Fetch command
    fetch_parser = subparsers.add_parser("fetch", help="Fetch movies from cinema sources")
    fetch_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without making actual requests",
    )
    fetch_parser.add_argument(
        "--source",
        type=str,
        default="kinoteatr",
        help="Cinema source to fetch from",
    )

    # Score command
    score_parser = subparsers.add_parser("score", help="Score a movie against your taste profile")
    score_parser.add_argument(
        "--title", "-t",
        type=str,
        required=True,
        help="Movie title to score",
    )
    score_parser.add_argument(
        "--genres", "-g",
        type=str,
        default="",
        help="Comma-separated list of genres",
    )
    score_parser.add_argument(
        "--directors", "-d",
        type=str,
        default="",
        help="Comma-separated list of directors",
    )
    score_parser.add_argument(
        "--taste-file",
        type=str,
        default="taste.yaml",
        help="Path to taste profile YAML file",
    )

    # Digest command
    digest_parser = subparsers.add_parser("digest", help="Generate daily digest")
    digest_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without sending notifications",
    )
    digest_parser.add_argument(
        "--taste-file",
        type=str,
        default="taste.yaml",
        help="Path to taste profile YAML file",
    )
    digest_parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output file for digest (default: stdout)",
    )

    return parser


def send_notification(digest_data: dict) -> bool:
    """Send digest notification (placeholder for Telegram integration)."""
    # This would integrate with the Telegram delivery module
    # For now, it's a placeholder
    return True


def cmd_fetch(args) -> int:
    """Execute the fetch command."""
    if args.verbose:
        print(f"Fetching from {args.source}...")
        print(f"Config: {args.config}")

    if args.dry_run:
        print("Dry run mode - no actual requests will be made")
        return 0

    # Check config file exists
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Error: Config file not found: {args.config}", file=sys.stderr)
        return 1

    # Actual fetch logic would go here
    print("Fetch not yet implemented")
    return 0


def cmd_score(args) -> int:
    """Execute the score command."""
    from cinetaste_v2.domain.movie import Movie
    from cinetaste_v2.domain.taste_profile import TasteProfile
    from cinetaste_v2.scoring.engine import TasteEngine
    from cinetaste_v2.persistence.taste_loader import TasteLoader

    if args.verbose:
        print(f"Scoring movie: {args.title}")

    # Load taste profile
    taste_path = Path(args.taste_file)
    profile = TasteProfile()

    if taste_path.exists():
        try:
            loader = TasteLoader()
            profile = loader.load(str(taste_path))
        except Exception as e:
            if args.verbose:
                print(f"Warning: Could not load taste profile: {e}")
            # Continue with empty profile
    else:
        if args.verbose:
            print(f"Warning: Taste file not found: {args.taste_file}")

    # Create movie
    genres = [g.strip() for g in args.genres.split(",") if g.strip()]
    directors = [d.strip() for d in args.directors.split(",") if d.strip()]

    movie = Movie(
        id=args.title.lower().replace(" ", "-"),
        title=args.title,
        genres=genres,
        directors=directors,
    )

    # Score the movie
    settings = {
        "taste": {"scoring_weights": {
            "genre_affinity": 0.30,
            "director_affinity": 0.15,
            "actor_affinity": 0.10,
            "historical_ratings": 0.25,
            "context_rules": 0.05,
            "inferred_patterns": 0.15,
        }},
        "recommendations": {"thresholds": {
            "must_see": 8.0,
            "recommended": 6.0,
            "maybe": 4.0,
        }},
    }

    engine = TasteEngine(profile, settings)
    result = engine.score_movie(movie, {})

    # Categorize the movie
    category = engine.categorize_movie(result.score)

    # Output result
    print(f"\nMovie: {args.title}")
    print(f"Score: {result.score:.1f}/10")
    print(f"Category: {category.value}")
    print(f"Explanation: {result.explanation}")

    return 0


def cmd_digest(args) -> int:
    """Execute the digest command."""
    if args.verbose:
        print("Generating digest...")
        print(f"Config: {args.config}")
        print(f"Taste file: {args.taste_file}")

    if args.dry_run:
        print("Dry run mode - no notifications will be sent")

    # Check config file
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Error: Config file not found: {args.config}", file=sys.stderr)
        return 1

    # Actual digest generation would go here
    print("Digest generation not yet fully implemented")
    print("Would generate digest with config from:", args.config)

    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """
    Main entry point for the CLI.

    Args:
        argv: Command line arguments (defaults to sys.argv[1:])

    Returns:
        Exit code (0 for success, non-zero for error)
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    # No command specified
    if not args.command:
        parser.print_help()
        return 1

    # Dispatch to command handler
    commands = {
        "fetch": cmd_fetch,
        "score": cmd_score,
        "digest": cmd_digest,
    }

    handler = commands.get(args.command)
    if handler:
        try:
            return handler(args)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
    else:
        print(f"Unknown command: {args.command}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
