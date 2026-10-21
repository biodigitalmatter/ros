{
  lib,
  buildPythonPackage,
  pytestCheckHook,
  setuptools,

  click,
  compas,
  openvdb,
}:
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

  pythonImportsCheck = [ "trail_seekers" ];

  meta = {
    description = "Agents tracing paths across reconstructed surfaces";
    license = lib.licenses.asl20;
    maintainers = with lib.maintainers; [ tetov ];
    mainProgram = "trail-seekers";
  };
}
