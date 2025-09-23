#!/usr/bin/env python3
"""
Add user script for Legal Simulation Platform.

Usage:
    python scripts/add_user.py --email jaylen.johnson1800@gmail.com --name "Jaylen Johnson" --role admin
"""

import asyncio
import argparse
import os
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from services.shared.db.session import get_session
from services.shared.services.database_service import DatabaseService


async def add_user(email: str, name: str, role: str = "viewer"):
    """Add a user to the database."""
    
    # Validate role
    valid_roles = ["admin", "attorney", "paralegal", "viewer"]
    if role not in valid_roles:
        print(f"Error: Invalid role '{role}'. Must be one of: {', '.join(valid_roles)}")
        return False
    
    session = await get_session()
    db_service = DatabaseService(session)
    
    try:
        # Check if user already exists
        existing_user = await db_service.get_user_by_email(email)
        if existing_user:
            print(f"User with email '{email}' already exists.")
            return False
        
        # Create user
        user = await db_service.create_user(
            email=email,
            name=name,
            role=role
        )
        
        print(f"✅ User created successfully!")
        print(f"   Email: {user.email}")
        print(f"   Name: {user.name}")
        print(f"   Role: {user.role}")
        print(f"   ID: {user.id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating user: {e}")
        return False
    finally:
        await session.close()


async def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Add user to Legal Simulation Platform")
    parser.add_argument("--email", required=True, help="User email address")
    parser.add_argument("--name", required=True, help="User full name")
    parser.add_argument("--role", default="viewer", 
                       choices=["admin", "attorney", "paralegal", "viewer"],
                       help="User role (default: viewer)")
    
    args = parser.parse_args()
    
    # Set database URL if not already set
    if not os.getenv("DATABASE_URL"):
        os.environ["DATABASE_URL"] = "postgresql+asyncpg://legal_sim:password@localhost:5432/legal_sim"
    
    print(f"Adding user: {args.email} ({args.name}) as {args.role}")
    
    success = await add_user(args.email, args.name, args.role)
    
    if success:
        print("\n🎉 User added successfully!")
        print("Note: This user can now log in to the system.")
    else:
        print("\n❌ Failed to add user.")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
