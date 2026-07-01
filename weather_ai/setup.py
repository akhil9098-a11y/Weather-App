"""
weather_ai/setup.py
"""
from setuptools import setup, find_packages

setup(
    name             = "weather_ai",
    version          = "0.1.0",
    description      = "Satellite-driven 7-day weather prediction using NASA MODIS data",
    author           = "Weather AI Project",
    python_requires  = ">=3.10",
    packages         = find_packages(where="src"),
    package_dir      = {"": "src"},
    install_requires = [
        line.strip()
        for line in open("requirements.txt")
        if line.strip() and not line.startswith("#")
    ],
    classifiers = [
        "Programming Language :: Python :: 3",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Scientific/Engineering :: Atmospheric Science",
    ],
)
