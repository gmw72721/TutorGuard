"""Compatibility packaging for older pip versions."""

from setuptools import find_packages, setup

setup(
    name="tutorguard",
    version="0.1.0",
    description="Backend-only professor/admin MVP for configuring AI homework tutoring behavior.",
    packages=find_packages(include=["app", "app.*"]),
    python_requires=">=3.11",
    install_requires=[
        "alembic>=1.13.0",
        "fastapi>=0.115.0",
        "httpx>=0.27.0",
        "openai>=1.99.0",
        "psycopg[binary]>=3.2.0",
        "python-multipart>=0.0.9",
        "pydantic>=2.8.0",
        "pydantic-settings>=2.4.0",
        "sqlalchemy>=2.0.0",
        "uvicorn[standard]>=0.30.0",
    ],
    extras_require={
        "dev": [
            "pytest>=8.0.0",
            "pytest-asyncio>=0.23.0",
            "ruff>=0.6.0",
        ]
    },
)
