# SPDX-FileCopyrightText: (C) 2026 Anton Tetov Johansson <anton@tetov.se>
# SPDX-License-Identifier: Apache-2.0

import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def local_ros_discovery():
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.delenv("ROS_DISCOVERY_SERVER", raising=False)
        monkeypatch.delenv("ROS_STATIC_PEERS", raising=False)
        monkeypatch.delenv("ROS_SUPER_CLIENT", raising=False)
        monkeypatch.setenv("ROS_AUTOMATIC_DISCOVERY_RANGE", "LOCALHOST")
        monkeypatch.setenv("ROS_DOMAIN_ID", str(100 + os.getpid() % 100))
        yield
