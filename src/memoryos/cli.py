#!/usr/bin/env python3
import argparse
import json
import subprocess
import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parents[1]
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from memoryos.core.checkpoint import CheckpointEngine
from memoryos.core.event_writer import log_event
from memoryos.core.indexer import build_timeline_index
from memoryos.core.init import initialize_memory_repo
from memoryos.core.query import query_timeline
from memoryos.core.tlb import MemTLB
from memoryos.core.writer import create_decision_adr


def detect_gpu():
    try:
        from memoryos.gpu_backends import MultiGPUDetector
        prof = MultiGPUDetector.get_active_profile()
        if prof.vendor == "nvidia":
            return f"NVIDIA: {prof.device_name}"
        elif prof.vendor == "amd":
            return f"AMD: {prof.device_name}"
        elif prof.vendor == "handheld_apu":
            return f"Handheld APU: {prof.device_name}"
    except Exception:
        pass

    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0 and result.stdout.strip():
            return f"NVIDIA: {result.stdout.strip().splitlines()[0]}"
    except Exception:
        pass
    try:
        result = subprocess.run(["rocm-smi", "--showproductname"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            return "AMD ROCm"
    except Exception:
        pass
    return "CPU Mode (No Dedicated GPU Detected)"


def main():
    parser = argparse.ArgumentParser(prog="memoryos", description="MemoryOS CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Init
    init_parser = subparsers.add_parser("init", help="Initialize memory repository")
    init_parser.add_argument("--path", type=str, default=".", help="Target directory")

    # Log Decision
    log_parser = subparsers.add_parser("log", help="Log entries")
    log_sub = log_parser.add_subparsers(dest="log_type", required=True)

    dec_parser = log_sub.add_parser("decision", help="Log an ADR")
    dec_parser.add_argument("--title", required=True)
    dec_parser.add_argument("--decision", required=True)
    dec_parser.add_argument("--reason", required=True)
    dec_parser.add_argument("--evidence", default="N/A")
    dec_parser.add_argument("--outcome", default="Pending")

    event_parser = log_sub.add_parser("event", help="Log an operational event")
    event_parser.add_argument("--type", required=True)
    event_parser.add_argument(
        "--context",
        type=str,
        default="{}",
        help="JSON string of context (status, priority, etc.)",
    )

    # Index
    subparsers.add_parser("index", help="Build timeline index.json")

    # TLB
    tlb_parser = subparsers.add_parser("tlb", help="Manage Mem-TLB cache")
    tlb_parser.add_argument("--show", action="store_true", help="Show hot cache contents")
    tlb_parser.add_argument("--access", type=str, help="Access a memory block by ID")

    # Checkpoint
    cp_parser = subparsers.add_parser("checkpoint", help="Manage checkpoints")
    cp_parser.add_argument("--save", action="store_true", help="Save current state")
    cp_parser.add_argument("--load", type=str, help="Load checkpoint by name")

    # Query
    query_parser = subparsers.add_parser("query", help="Query the timeline")
    query_parser.add_argument("--tag", type=str, help="Filter by tag")

    # Hardware
    subparsers.add_parser("hw", help="Detect hardware capabilities")

    # Heat-Stream (registered BEFORE parse_args!)
    subparsers.add_parser("heat", help="Scan hot memories via MemoryHeatStream")

    # ACP (Agent Client Protocol JSON-RPC 2.0 over stdio)
    acp_parser = subparsers.add_parser("acp", help="Start Agent Client Protocol (ACP) JSON-RPC 2.0 stdio server")
    acp_parser.add_argument("--cwd", type=str, default=".", help="Default workspace directory")
    acp_parser.add_argument("--validate-manifest", action="store_true", help="Validate ACP registry agent.json")
    acp_parser.add_argument("--print-connectors", action="store_true", help="Print Zed & JetBrains ACP configs")

    # Glass Box Trust Receipt Verifier
    tv_parser = subparsers.add_parser("trust-verify", help="Verify a .jtrust.json Glass Box Trust Receipt offline")
    tv_parser.add_argument("receipt_file", type=str, help="Path to .jtrust.json file")
    tv_parser.add_argument("--json", action="store_true", help="Print JSON verification report")
    tv_parser.add_argument("--markdown", action="store_true", help="Print GitHub Markdown Trust Receipt")

    # Frank Isolated Worktree Issue Fixer
    fix_parser = subparsers.add_parser("fix-issue", help="Dispatch Frank Issue Fixer in an isolated git worktree")
    fix_parser.add_argument("--issue", type=str, default="", help="GitHub issue URL or owner/repo#num")
    fix_parser.add_argument("--title", type=str, default="", help="Local issue title")
    fix_parser.add_argument("--body", type=str, default="", help="Local issue description")
    fix_parser.add_argument("--repo", type=str, default=".", help="Git repository root")
    fix_parser.add_argument("--file", action="append", default=[], help="Target relative file path")
    fix_parser.add_argument("--test-cmd", type=str, default="", help="Allowlisted test command")
    fix_parser.add_argument("--out-receipt", type=str, default="", help="Write .jtrust.json receipt to path")
    fix_parser.add_argument("--json", action="store_true", help="Print JSON output")

    args = parser.parse_args()
    target_path = Path(args.path) if hasattr(args, "path") else Path(".")

    if args.command == "init":
        print(f"Initializing memory repository at {target_path.resolve()}...")
        initialize_memory_repo(target_path)
        print("Memory repository initialized.")

    elif args.command == "log":
        if args.log_type == "decision":
            impact = {}
            create_decision_adr(
                args.title,
                args.decision,
                args.reason,
                args.evidence,
                args.outcome,
                impact,
                target_path,
            )
            print(f"ADR logged: {args.title}")
            build_timeline_index(target_path)
        elif args.log_type == "event":
            context = json.loads(args.context)
            log_event(args.type, context, target_path)
            print(f"Event logged: {args.type}")
            build_timeline_index(target_path)

    elif args.command == "index":
        build_timeline_index(target_path)
        print(f"Timeline index built at {target_path.resolve()}/memory/timeline/index.json")

    elif args.command == "tlb":
        tlb = MemTLB()
        if args.show:
            print("Hot Cache:")
            for bid, block in tlb.hot_cache.items():
                print(f"  {bid} (Heat: {block['heat']:.2f})")
        elif args.access:
            res = tlb.access(args.access)
            print(f"Accessed: {res}")

    elif args.command == "checkpoint":
        engine = CheckpointEngine(target_path)
        if args.save:
            engine.save()
        elif args.load:
            engine.load(args.load)

    elif args.command == "query":
        results = query_timeline(target_path, args.tag)
        print(json.dumps(results, indent=2))

    elif args.command == "hw":
        print(f"Hardware Profile: {detect_gpu()}")

    elif args.command == "heat":
        from memoryos.core.heat_stream import MemoryHeatStream

        hs = MemoryHeatStream()
        hot = hs.scan_for_hot_memories()
        print(f"Hot memories scanned ({len(hot)} active blocks).")

    elif args.command == "acp":
        from memoryos.acp_stdio import main as acp_main

        acp_argv = ["--cwd", str(Path(args.cwd).resolve())]
        if args.validate_manifest:
            acp_argv.append("--validate-manifest")
        if args.print_connectors:
            acp_argv.append("--print-connectors")
        raise SystemExit(acp_main(acp_argv))

    elif args.command == "trust-verify":
        from memoryos.trust_receipts import main as tv_main

        tv_argv = ["verify", args.receipt_file]
        if args.json:
            tv_argv.append("--json")
        if args.markdown:
            tv_argv.append("--markdown")
        raise SystemExit(tv_main(tv_argv))

    elif args.command == "fix-issue":
        from memoryos.issue_fixer import main as fix_main

        fix_argv = ["--repo", str(Path(args.repo).resolve())]
        if args.issue:
            fix_argv.extend(["--issue", args.issue])
        if args.title:
            fix_argv.extend(["--title", args.title])
        if args.body:
            fix_argv.extend(["--body", args.body])
        for rel_f in args.file or []:
            fix_argv.extend(["--file", rel_f])
        if args.test_cmd:
            fix_argv.extend(["--test-cmd", args.test_cmd])
        if args.out_receipt:
            fix_argv.extend(["--out-receipt", args.out_receipt])
        if args.json:
            fix_argv.append("--json")
        raise SystemExit(fix_main(fix_argv))

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
