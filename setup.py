#!/usr/bin/env python3
"""
AI-NAS Upgrade System Setup Script
"""

from setuptools import setup, find_packages
import os

# 读取README文件
def read_readme():
    with open("README.md", "r", encoding="utf-8") as fh:
        return fh.read()

# 读取requirements文件
def read_requirements():
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        return [line.strip() for line in fh if line.strip() and not line.startswith("#")]

# 读取版本信息
def read_version():
    with open("ai_nas_upgrade/__version__.py", "r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("__version__"):
                return line.split("=")[1].strip().strip('"').strip("'")
    return "1.0.0"

setup(
    name="ai-nas-upgrade",
    version=read_version(),
    author="AI-NAS Team",
    author_email="team@ai-nas.com",
    description="AI-NAS升级管理系统",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/ai-nas/ai-nas-upgrade",
    project_urls={
        "Bug Reports": "https://github.com/ai-nas/ai-nas-upgrade/issues",
        "Source": "https://github.com/ai-nas/ai-nas-upgrade",
        "Documentation": "https://ai-nas-upgrade.readthedocs.io",
    },
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: System :: Systems Administration",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.5.0",
            "pre-commit>=3.4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "ai-nas-upgrade=ai_nas_upgrade.cli:main",
            "ai-nas-upgrade-server=ai_nas_upgrade.ui.web_ui:start_server",
            "ai-nas-upgrade-check=ai_nas_upgrade.cli:check_updates",
        ],
    },
    package_data={
        "ai_nas_upgrade": [
            "templates/*.html",
            "static/*.css",
            "static/*.js",
            "config/*.conf",
        ],
    },
    include_package_data=True,
    zip_safe=False,
    keywords="ai-nas upgrade version-management automation",
    license="MIT",
)
