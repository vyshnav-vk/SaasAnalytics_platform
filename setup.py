#!/usr/bin/env python3
"""
setup.py — First-time project setup
Run: python setup.py
"""
import os
import sys
import subprocess


def run(cmd: list, desc: str):
    print(f"\n→ {desc}")
    result = subprocess.run(cmd, capture_output=False)
    if result.returncode != 0:
        print(f"  ✗ Failed: {' '.join(cmd)}")
        return False
    print(f"  ✓ Done")
    return True


def main():
    print("=" * 50)
    print("  SaaS Analytics Platform — Setup")
    print("=" * 50)

    # 1. Copy .env
    if not os.path.exists(".env"):
        if os.path.exists(".env.example"):
            import shutil
            shutil.copy(".env.example", ".env")
            print("\n→ Created .env from .env.example")
            print("  ⚠️  Edit .env with your DB credentials before continuing.")
            response = input("  Press Enter once .env is configured, or Ctrl+C to exit...")
        else:
            print("  ✗ .env.example not found")
            sys.exit(1)
    else:
        print("\n→ .env already exists ✓")

    # 2. Install dependencies
    run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], "Installing dependencies")

    # 3. Create DB tables
    run([sys.executable, "database/migrations/001_initial_schema.py"], "Creating database schema")

    # 4. Seed demo data
    seed = input("\n→ Seed demo data? (y/n): ").strip().lower()
    if seed == "y":
        run([sys.executable, "database/seeds/seed_demo_data.py"], "Seeding demo data")

    print("\n" + "=" * 50)
    print("  ✅ Setup complete!")
    print("  Run: streamlit run main.py")
    print("=" * 50)


if __name__ == "__main__":
    main()
