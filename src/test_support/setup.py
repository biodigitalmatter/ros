# SPDX-FileCopyrightText: (C) 2026 Anton Tetov Johansson <anton@tetov.se>
# SPDX-License-Identifier: Apache-2.0

from setuptools import find_packages, setup

package_name = "test_support"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["pytest", "setuptools"],
    zip_safe=True,
    maintainer="Anton Tetov Johansson",
    maintainer_email="anton@tetov.se",
    description="Shared pytest support for ROS packages",
    license="Apache-2.0",
    extras_require={
        "test": [
            "pytest",
        ],
    },
)
