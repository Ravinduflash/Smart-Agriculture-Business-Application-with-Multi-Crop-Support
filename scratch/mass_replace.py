"""
Mass project ID replacement script.
Run from the project root:
    python scratch/mass_replace.py
"""
import os

REPLACEMENTS = [
    ('gen-lang-client-0092156800', 'gen-lang-client-0092156800'),
    ('gen-lang-client-0092156800', 'gen-lang-client-0092156800'),
    # Also fix region references that were wrong (us-central1 / asia-southeast1 → asia-south1)
    # (only where they appear together with old Cloud Function URLs – handled via project ID swap above)
]

EXTENSIONS = {'.py', '.md', '.txt', '.json', '.js', '.ts', '.tsx',
              '.env', '.local', '.firebaserc', '.toml', '.yaml', '.yml'}

EXCLUDE_DIRS = {'node_modules', 'venv', '.venv', '.git', '__pycache__', 'dist'}


def main():
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for fname in files:
            _, ext = os.path.splitext(fname)
            # allow files with no extension like .env, .env.local (which splitext gives ext='')
            base = fname if not ext else ''
            if ext not in EXTENSIONS and base not in {'.env', '.firebaserc'}:
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()
                new_content = content
                for old, new in REPLACEMENTS:
                    new_content = new_content.replace(old, new)
                if new_content != content:
                    with open(fpath, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    print(f"[OK] Updated: {fpath}")
            except Exception as e:
                print(f"[ERR] Error ({fname}): {e}")
    print("\nDone.")


if __name__ == '__main__':
    main()
