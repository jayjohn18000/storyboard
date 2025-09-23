#!/usr/bin/env python3
"""
Simple script to add a user to the database using direct SQL.

Usage:
    python scripts/add_user_simple.py
"""

import psycopg2
import uuid
from datetime import datetime


def add_user():
    """Add user to the database."""
    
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
        cursor = conn.cursor()
        
        # Check if user already exists
        cursor.execute("SELECT id FROM users WHERE email = %s", ('jaylen.johnson@gmail.com',))
        existing_user = cursor.fetchone()
        
        if existing_user:
            print("✅ User already exists!")
            print(f"   Email: jaylen.johnson@gmail.com")
            print(f"   ID: {existing_user[0]}")
            return True
        
        # Create user
        user_id = str(uuid.uuid4())
        cursor.execute("""
            INSERT INTO users (id, email, name, role, created_at, updated_at, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            user_id,
            'jaylen.johnson@gmail.com',
            'Jaylen Johnson',
            'admin',
            datetime.utcnow(),
            datetime.utcnow(),
            True
        ))
        
        # Commit transaction
        conn.commit()
        
        print("✅ User created successfully!")
        print(f"   Email: jaylen.johnson@gmail.com")
        print(f"   Name: Jaylen Johnson")
        print(f"   Role: admin")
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
    success = add_user()
    
    if success:
        print("\n🎉 User added successfully!")
        print("Note: This user can now log in to the system.")
        print("Password: password")
    else:
        print("\n❌ Failed to add user.")
