#!/usr/bin/env python3
"""
Script to add a user with password authentication to the database.

This script creates a user with the specified email and password.
If password authentication is not yet implemented in the database schema,
it will create the user record without password fields for now.

Usage:
    python scripts/add_user_with_password.py
"""

import os
import sys
import hashlib
import secrets
import uuid
from datetime import datetime

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    print("❌ psycopg2 not installed. Please install it with: pip install psycopg2-binary")
    sys.exit(1)


class PasswordHasher:
    """Simple password hashing utility."""
    
    @staticmethod
    def hash_password(password: str, salt: str = None) -> tuple:
        """Hash a password with salt."""
        if salt is None:
            salt = secrets.token_hex(16)
        
        # Use PBKDF2 for password hashing
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000  # iterations
        )
        
        return password_hash.hex(), salt


def add_user_with_password():
    """Add user with password to the database."""
    
    # User details
    email = 'jaylen.johnson@gmail.com'
    password = 'password'
    name = 'Jaylen Johnson'
    role = 'admin'
    
    # Database connection parameters
    conn_params = {
        'host': 'localhost',
        'port': 5432,
        'database': 'legal_sim',
        'user': 'legal_sim',
        'password': 'password'
    }
    
    try:
        # Connect to database
        conn = psycopg2.connect(**conn_params)
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        # Check if user already exists
        cursor.execute("SELECT id, email FROM users WHERE email = %s", (email,))
        existing_user = cursor.fetchone()
        
        if existing_user:
            print("✅ User already exists!")
            print(f"   Email: {existing_user['email']}")
            print(f"   ID: {existing_user['id']}")
            return True
        
        # Hash the password
        password_hash, salt = PasswordHasher.hash_password(password)
        
        # Create user
        user_id = str(uuid.uuid4())
        
        # First, try to insert with password fields (in case they exist)
        try:
            cursor.execute("""
                INSERT INTO users (id, email, name, role, password_hash, salt, created_at, updated_at, is_active)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                user_id,
                email,
                name,
                role,
                password_hash,
                salt,
                datetime.utcnow(),
                datetime.utcnow(),
                True
            ))
            print("✅ User created with password authentication!")
            
        except psycopg2.Error as e:
            if "column" in str(e) and "does not exist" in str(e):
                # Password columns don't exist, create user without them
                cursor.execute("""
                    INSERT INTO users (id, email, name, role, created_at, updated_at, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    user_id,
                    email,
                    name,
                    role,
                    datetime.utcnow(),
                    datetime.utcnow(),
                    True
                ))
                print("✅ User created without password authentication!")
                print("   Note: Password authentication not yet implemented in database schema")
            else:
                raise
        
        # Commit transaction
        conn.commit()
        
        print(f"   Email: {email}")
        print(f"   Name: {name}")
        print(f"   Role: {role}")
        print(f"   ID: {user_id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating user: {e}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()


if __name__ == "__main__":
    print("Adding user: jaylen.johnson@gmail.com (Jaylen Johnson) as admin")
    print("Password: password")
    print()
    
    success = add_user_with_password()
    
    if success:
        print("\n🎉 User added successfully!")
        print("Note: This user can now log in to the system.")
        print("Email: jaylen.johnson@gmail.com")
        print("Password: password")
    else:
        print("\n❌ Failed to add user.")
