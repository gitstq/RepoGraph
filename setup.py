from setuptools import setup, find_packages

setup(
    name="repograph",
    version="0.1.0",
    description="A lightweight code repository knowledge graph generator and query CLI tool",
    author="RepoGraph Contributors",
    license="MIT",
    python_requires=">=3.9",
    packages=find_packages(include=["repograph*"]),
    package_data={
        "repograph": ["py.typed"],
    },
    entry_points={
        "console_scripts": [
            "repograph=repograph.cli:main",
        ],
    },
    install_requires=[],
    extras_require={
        "rich": ["rich>=13.0"],
        "dev": ["pytest>=7.0", "pytest-cov>=4.0"],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
)
