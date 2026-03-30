"""
Install script for Guardrails-AI project.
Handles Windows ARM64 compatibility issues:
  - pandas 3.x has no ARM64 wheel for v2.x (streamlit wants pandas<3)
  - tiktoken/pyarrow have no ARM64 wheels

Usage: python install.py
"""
import subprocess
import sys


def pip(*args):
    cmd = [sys.executable, "-m", "pip", "install", *args]
    print(f"\n> pip install {' '.join(args)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        # Only fail if it's not just a dependency conflict warning
        if "ERROR" in result.stderr and "conflicting" not in result.stderr.lower():
            print(result.stderr)
            return False
    return True


def main():
    print("=" * 55)
    print("  Guardrails-AI Installer (Windows ARM64 Compatible)")
    print("=" * 55)

    # Step 1: Core packages that install cleanly
    print("\n[1/3] Installing core packages...")
    pip("fastapi", "uvicorn", "openai", "supabase==2.13.0",
        "python-dotenv", "pydantic", "httpx")

    # Step 2: Streamlit WITHOUT dependency resolution
    #   - pandas 3.x is already installed and works fine
    #   - streamlit metadata says pandas<3 but it works with 3.x at runtime
    #   - pyarrow is optional (no ARM64 wheel exists)
    print("\n[2/3] Installing Streamlit (skipping pandas<3 constraint)...")
    pip("streamlit", "--no-deps")

    # Step 3: Streamlit's actual runtime dependencies
    print("\n[3/3] Installing Streamlit runtime dependencies...")
    pip("altair", "blinker", "cachetools", "gitpython", "numpy",
        "pillow", "protobuf>=3.20,<7", "requests", "rich",
        "tenacity", "toml", "tornado", "watchdog", "jinja2",
        "pydeck", "markdown-it-py")

    # Verify everything works
    print("\n" + "=" * 55)
    print("  Verifying installation...")
    print("=" * 55)

    verify = subprocess.run(
        [sys.executable, "-c", """
import fastapi, uvicorn, openai, streamlit
from supabase import create_client
print(f"  fastapi    {fastapi.__version__}")
print(f"  uvicorn    {uvicorn.__version__}")
print(f"  openai     {openai.__version__}")
print(f"  streamlit  {streamlit.__version__}")
print(f"  supabase   OK")
print()
print("  All packages installed successfully!")
"""],
        capture_output=True, text=True
    )
    print(verify.stdout)
    if verify.returncode != 0:
        print("  WARNING: Some imports failed:")
        print(verify.stderr)
    else:
        print("=" * 55)
        print("""
  Next steps:
    1. cp .env.example .env   (then fill in your keys)
    2. Run scripts/create_tables.sql in Supabase SQL Editor
    3. python scripts/seed_data.py
    4. uvicorn backend.main:app --reload --port 8000
    5. streamlit run frontend/app.py
""")


if __name__ == "__main__":
    main()
