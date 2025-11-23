"""
Code-Guardian 设置脚本
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="code-guardian",
    version="0.1.0",
    author="Code-Guardian Team",
    author_email="contact@code-guardian.dev",
    description="AI-powered PR code review system with multi-agent architecture",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/code-guardian-dev/code-guardian",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Quality Assurance",
    ],
    python_requires=">=3.10",
    install_requires=[
        "python-dotenv>=1.0.0",
        "pydantic>=2.5.0",
        "langchain>=0.1.0",
        "langgraph>=0.0.15",
        "zhipuai>=2.0.0",
        "fastapi>=0.104.1",
        "uvicorn>=0.24.0",
        "PyGithub>=2.1.1",
        "GitPython>=3.1.40",
        "requests>=2.31.0",
        "sqlalchemy>=2.0.23",
        "psycopg2-binary>=2.9.9",
        "chromadb>=0.4.18",
        "pandas>=2.1.3",
        "numpy>=1.26.2",
        "streamlit>=1.29.0",
        "plotly>=5.18.0",
        "python-json-logger>=2.0.7",
        "aiohttp>=3.9.1",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.0",
            "black>=23.0",
            "flake8>=6.0",
            "mypy>=1.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "code-guardian=app:main",
        ],
    },
)
