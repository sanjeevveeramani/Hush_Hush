import subprocess
import tempfile
import os

def run_in_sandbox(code: str, stdin_data: str):
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".py") as tmp:
            tmp.write(code.encode())
            tmp_path = tmp.name

        cmd = [
            "docker", "run", "--rm",
            "-i",  
            "-v", f"{tmp_path}:/app/code.py",
            "python:3.9-slim", "python", "/app/code.py"
        ]

        result = subprocess.run(
            cmd,
            input=stdin_data.encode(),   
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=5
        )

        os.remove(tmp_path)
        return result.stdout.decode(), result.stderr.decode()

    except Exception as e:
        return "", str(e)


