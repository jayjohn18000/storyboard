#!/usr/bin/env python3
"""
Verify user creation script.
"""

import subprocess
import sys


def verify_user():
    """Verify the user was created."""
    try:
        # Run the database query
        result = subprocess.run([
            'docker', 'exec', 'storyboard-postgres-1', 
            'psql', '-U', 'legal_sim', '-d', 'legal_sim', 
            '-c', "SELECT id, email, name, role, created_at FROM users WHERE email = 'jaylen.johnson1800@gmail.com';"
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ User verification successful!")
            print("Database query result:")
            print(result.stdout)
            return True
        else:
            print("❌ User verification failed!")
            print("Error:", result.stderr)
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Database query timed out")
        return False
    except Exception as e:
        print(f"❌ Error verifying user: {e}")
        return False


if __name__ == "__main__":
    success = verify_user()
    sys.exit(0 if success else 1)
