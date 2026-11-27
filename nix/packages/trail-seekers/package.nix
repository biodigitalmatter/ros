{
  lib,
  buildPythonPackage,
  fetchurl,
  pytestCheckHook,
  setuptools,

  click,
  compas,
  openvdb,
}:
let
  stanfordBunny = fetchurl {
    url = "https://media.githubusercontent.com/media/AcademySoftwareFoundation/openvdb-website/master/download/models/bunny.vdb";
    hash = "sha256-bW8Tjr0kzxnZ/SFU5600Z7VXkTOan9eH4iLQvTyYSCU=";
  };
in
buildPythonPackage {
  pname = "trail-seekers";
  version = "0.1.0";
  pyproject = true;

  src = ../../../src/trail_seekers;

  build-system = [ setuptools ];

  dependencies = [
    click
    compas
    openvdb
  ];

  nativeCheckInputs = [ pytestCheckHook ];

  pytestFlags = [ "-rP" ];

  preCheck = ''
    export TRAIL_SEEKERS_BUNNY_VDB=${stanfordBunny}
  '';

  pythonImportsCheck = [ "trail_seekers" ];

  meta = {
    description = "Agents tracing paths across reconstructed surfaces";
    license = lib.licenses.asl20;
    maintainers = with lib.maintainers; [ tetov ];
    mainProgram = "trail-seekers";
  };
}
