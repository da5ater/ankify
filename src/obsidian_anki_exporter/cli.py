"""
Obsidian Anki Exporter - Export Obsidian notes to Anki via Gemini Gems.

Usage:
    obsidian-anki-exporter export <paths>...     Export notes to Anki TSV
    obsidian-anki-exporter launch-browser        Start Chrome with remote debugging
    obsidian-anki-exporter config                Show/initialize configuration
    obsidian-anki-exporter install-browsers      Install Playwright Chromium

Examples:
    # First time setup
    obsidian-anki-exporter config --init
    obsidian-anki-exporter launch-browser

    # Then export notes (in another terminal)
    obsidian-anki-exporter export ~/vault/notes/
    obsidian-anki-exporter export ~/vault/topic.md --max 5
"""
import argparse
import subprocess
import sys
from pathlib import Path

from .config import Config, CONFIG_FILE, find_chrome
from .notes import collect_markdown_files, read_note_text
from .obsidian import build_obsidian_open_url
from .gemini import run_gemini_gem_export


def cmd_config(args: argparse.Namespace) -> int:
    """Show or initialize configuration."""
    cfg = Config.load()

    if args.init or not CONFIG_FILE.exists():
        print("Initializing configuration...")
        if not cfg.gem_url:
            cfg.gem_url = input("Gemini Gem URL: ").strip()
        if not cfg.vault_name:
            cfg.vault_name = input("Obsidian vault name: ").strip()
        if not cfg.vault_path:
            cfg.vault_path = input("Obsidian vault path (absolute): ").strip()
        cfg.save()
        print(f"\nConfig saved to: {CONFIG_FILE}")
        return 0

    print(f"Config file: {CONFIG_FILE}")
    print()
    if CONFIG_FILE.exists():
        print(CONFIG_FILE.read_text())
    else:
        print("(No config file found. Run with --init to create one)")
    return 0


def cmd_launch_browser(args: argparse.Namespace) -> int:
    """Launch Chrome with remote debugging enabled."""
    cfg = Config.load()

    chrome = cfg.chrome_path or find_chrome()
    if not chrome:
        print("Error: Could not find Chrome/Chromium.")
        print("Install Chrome or set 'chrome_path' in config file.")
        return 1

    port = args.port

    cmd = [
        chrome,
        f"--remote-debugging-port={port}",
        "--no-first-run",
        "--no-default-browser-check",
    ]

    # Use existing Chrome profile if requested
    if args.use_profile:
        # Default Chrome profile location on Linux
        profile_dir = Path("~/.config/google-chrome").expanduser()
        if not profile_dir.exists():
            profile_dir = Path("~/.config/chromium").expanduser()
        if profile_dir.exists():
            cmd.append(f"--user-data-dir={profile_dir}")
            print(f"Using existing profile: {profile_dir}")

    print(f"Launching Chrome with remote debugging on port {port}...")
    print(f"Command: {' '.join(cmd)}")
    print()
    print("⚠️  IMPORTANT: Close ALL other Chrome/Chromium windows first!")
    print()
    print("Keep this browser open and logged into Google.")
    print("Then in another terminal, run:")
    print("  obsidian-anki-exporter export <paths>")
    print()

    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        pass

    return 0


def cmd_export(args: argparse.Namespace) -> int:
    """Export notes to Anki TSV via Gemini."""
    cfg = Config.load()

    # CLI overrides
    if args.gem_url:
        cfg.gem_url = args.gem_url
    if args.vault_name:
        cfg.vault_name = args.vault_name
    if args.vault_path:
        cfg.vault_path = args.vault_path
    if args.cdp:
        cfg.cdp_url = args.cdp
    if args.max:
        cfg.max_notes = args.max

    # Validate
    missing = cfg.validate()
    if missing:
        print(f"Error: Missing required config: {', '.join(missing)}")
        print("Run 'obsidian-anki-exporter config --init' to set up.")
        return 1

    vault_root = Path(cfg.vault_path).expanduser().resolve()
    if not vault_root.exists():
        print(f"Error: Vault path does not exist: {vault_root}")
        return 1

    # Collect files - paths are relative to vault root
    input_paths = []
    for p in args.paths:
        path = Path(p).expanduser()
        # If not absolute, treat as relative to vault root
        if not path.is_absolute():
            path = vault_root / path
        input_paths.append(path)
    md_files = collect_markdown_files(input_paths)

    if cfg.max_notes:
        md_files = md_files[: cfg.max_notes]

    if not md_files:
        print("No .md files found.")
        return 2

    print(f"Found {len(md_files)} note(s) to process")

    # Prepare output
    if args.out:
        out_path = Path(args.out).expanduser()
    else:
        # Dynamic naming based on the first input path
        first_input = Path(args.paths[0]).expanduser()
        export_name = first_input.stem if first_input.is_file() else first_input.name
        # Fallback if name is empty (e.g. input was just "/")
        if not export_name:
            export_name = "export"
        
        # Use configured output directory
        out_dir = Path(cfg.output_dir).expanduser()
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{export_name}.tsv"

    out_path.write_text("", encoding="utf-8")

    # Build items
    items: list[tuple[Path, str, str]] = []
    for note_path in md_files:
        note_text = read_note_text(note_path)
        obsidian_url = build_obsidian_open_url(
            vault_name=cfg.vault_name,
            vault_root=vault_root,
            note_path=note_path,
        )
        items.append((note_path, note_text, obsidian_url))

    # Run export
    run_gemini_gem_export(
        gem_url=cfg.gem_url,
        notes=items,
        out_path=out_path,
        headed=True,
        profile_dir=None,
        profile_name=None,
        connect_cdp=cfg.cdp_url,
    )

    print(f"\nExport complete! Output: {out_path}")
    return 0


def cmd_install_browsers(args: argparse.Namespace) -> int:
    """Install Playwright browsers."""
    cmd = [sys.executable, "-m", "playwright", "install", "chromium"]
    return subprocess.call(cmd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="obsidian-anki-exporter",
        description="Export Obsidian notes to Anki via Gemini Gems.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # export command
    export_p = subparsers.add_parser("export", help="Export notes to Anki TSV")
    export_p.add_argument("paths", nargs="+", help="Note files or folders to process")
    export_p.add_argument("-o", "--out", help="Output TSV file")
    export_p.add_argument("-m", "--max", type=int, help="Max notes to process")
    export_p.add_argument("--gem-url", help="Override Gem URL from config")
    export_p.add_argument("--vault-name", help="Override vault name from config")
    export_p.add_argument("--vault-path", help="Override vault path from config")
    export_p.add_argument("--cdp", help="Chrome DevTools Protocol URL")

    # launch-browser command
    launch_p = subparsers.add_parser("launch-browser", help="Start Chrome with remote debugging")
    launch_p.add_argument("-p", "--port", default="9222", help="Debug port (default: 9222)")
    launch_p.add_argument("--use-profile", action="store_true", help="Use existing Chrome profile (keeps logins)")

    # config command
    config_p = subparsers.add_parser("config", help="Show/initialize configuration")
    config_p.add_argument("--init", action="store_true", help="Initialize config interactively")

    # install-browsers command
    subparsers.add_parser("install-browsers", help="Install Playwright Chromium")

    args = parser.parse_args(argv)

    if args.command == "export":
        return cmd_export(args)
    elif args.command == "launch-browser":
        return cmd_launch_browser(args)
    elif args.command == "config":
        return cmd_config(args)
    elif args.command == "install-browsers":
        return cmd_install_browsers(args)
    else:
        parser.print_help()
        return 0

    print(f"Wrote TSV to: {out_path}")
    return 0
