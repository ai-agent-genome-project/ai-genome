"""
build_app.py — Inject genome library data into the web app template.

Reads library/genome_library.json and injects it into app/index.html
as an inline JS constant, producing a self-contained HTML file.

Usage:
  python3 build_app.py                         # default paths
  python3 build_app.py --library path/to/lib   # custom library path
"""

import json
import os
import argparse


def build(library_path="library/genome_library.json",
          template_path="app/index.html",
          output_path="app/index.html"):
    """Inject library data into the HTML template."""

    if not os.path.exists(library_path):
        print(f"Error: Library not found at {library_path}")
        print("Run batch_encode.py first to generate the library.")
        return False

    with open(library_path) as f:
        library = json.load(f)

    with open(template_path) as f:
        template = f.read()

    if "%%LIBRARY_DATA%%" not in template:
        print("Warning: %%LIBRARY_DATA%% placeholder not found in template.")
        print("The library data may already be injected.")
        return False

    # Inject the library data as a JS constant
    html = template.replace("%%LIBRARY_DATA%%", json.dumps(library))

    with open(output_path, 'w') as f:
        f.write(html)

    size_kb = len(html) / 1024
    print(f"Built {output_path}")
    print(f"  {library['count']} agents, {len(library['categories'])} categories")
    print(f"  File size: {size_kb:.0f} KB")

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the AI Genome Library web app")
    parser.add_argument("--library", default="library/genome_library.json",
                        help="Path to genome_library.json")
    parser.add_argument("--template", default="app/template.html",
                        help="Path to HTML template")
    parser.add_argument("--output", default="app/index.html",
                        help="Output path for built HTML")

    args = parser.parse_args()
    build(args.library, args.template, args.output)
