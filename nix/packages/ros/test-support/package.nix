# SPDX-FileCopyrightText: (C) 2026 Anton Tetov Johansson <anton@tetov.se>
# SPDX-License-Identifier: Apache-2.0

{
  lib,
  buildRosPackage,
  python3Packages,
}:
buildRosPackage {
  pname = "ros-jazzy-test-support";
  version = "0.1.0";

  src = ../../../../src/test_support;

  buildType = "ament_python";
  propagatedBuildInputs = [ python3Packages.pytest ];

  meta = {
    description = "Shared pytest support for ROS packages";
    license = with lib.licenses; [ asl20 ];
  };
}
