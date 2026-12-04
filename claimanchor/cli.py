"""Command-line interface."""

import argparse
import json
import sys
from typing import List, Optional

from . import __version__
from .checker import check
from .examples import EXAMPLES, POLICY
from .text import split_sentences
from .web import serve

# Guards against accidentally feeding in a huge file.
MAX_FILE_BYTES = 1_000_000


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claimanchor",
        description="ClaimAnchor: check whether an answer is grounded in a reference.",
    )
    reference = parser.add_mutually_exclusive_group()
    reference.add_argument("--reference", metavar="FILE", help="reference policy file")
    reference.add_argument(
        "--reference-text", metavar="TEXT", help="reference as a string"
    )
    answer = parser.add_mutually_exclusive_group()
    answer.add_argument("--answer", metavar="FILE", help="answer file")
    answer.add_argument("--answer-text", metavar="TEXT", help="answer as a string")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="run the built-in examples")
    mode.add_argument("--serve", action="store_true", help="start the web interface")
    parser.add_argument(
        "--host", default="127.0.0.1", help="web interface address (default: %(default)s)"
    )
    parser.add_argument(
        "--port", type=int, default=8000, help="web interface port (default: %(default)s)"
    )
    parser.add_argument(
        "--extended",
        action="store_true",
        help="also report 'contradicted' and 'off_topic' verdicts",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def read_file(path: str) -> str:
    with open(path, "rb") as handle:
        data = handle.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f"{path} is larger than {MAX_FILE_BYTES} bytes")
    return data.decode("utf-8-sig")


def run_demo(extended: bool) -> dict:
    return {
        "reference": POLICY,
        "examples": [
            {"name": e["name"], **check(POLICY, e["answer"], extended)}
            for e in EXAMPLES
        ],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    inputs = (args.reference, args.reference_text, args.answer, args.answer_text)

    if (args.demo or args.serve) and any(value is not None for value in inputs):
        parser.error("--demo and --serve cannot be combined with reference or answer input")

    if args.serve:
        if not 0 <= args.port <= 65535:
            parser.error("--port must be between 0 and 65535")
        try:
            serve(args.host, args.port)
        except OSError as error:
            parser.error(f"could not start the server on port {args.port}: {error}")
        return 0

    if args.demo:
        output = run_demo(args.extended)
    else:
        if args.reference is None and args.reference_text is None:
            parser.error("provide --reference or --reference-text (or use --serve or --demo)")
        if args.answer is None and args.answer_text is None:
            parser.error("provide --answer or --answer-text (or use --demo)")
        try:
            reference = (
                args.reference_text
                if args.reference is None
                else read_file(args.reference)
            )
            answer = (
                args.answer_text if args.answer is None else read_file(args.answer)
            )
        except (OSError, ValueError) as error:  # ValueError covers bad encoding
            parser.error(f"could not read input (files must be UTF-8): {error}")
        if not split_sentences(reference):
            parser.error("the reference is empty")
        if not split_sentences(answer):
            parser.error("the answer contains no claims")
        output = check(reference, answer, args.extended)

    json.dump(output, sys.stdout, indent=2)
    print()
    return 0
