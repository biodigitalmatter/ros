{
  nanobind,
  numpy,
  openvdb,
  python,
  toPythonModule,
}:
toPythonModule (
  openvdb.overrideAttrs (old: {
    nativeBuildInputs = old.nativeBuildInputs ++ [
      nanobind
      python
    ];

    propagatedBuildInputs = (old.propagatedBuildInputs or [ ]) ++ [ numpy ];

    cmakeFlags = old.cmakeFlags ++ [
      "-DOPENVDB_BUILD_PYTHON_MODULE=ON"
      "-DOPENVDB_BUILD_PYTHON_UNITTESTS=OFF"
      "-DUSE_NUMPY=ON"
      "-DVDB_PYTHON_INSTALL_DIRECTORY=${python.sitePackages}"
      "-Dnanobind_DIR=${nanobind}/${python.sitePackages}/nanobind/cmake"
    ];

    postInstall = (old.postInstall or "") + ''
      metadata="$out/${python.sitePackages}/openvdb-${old.version}.dist-info"
      mkdir -p "$metadata"
      cat > "$metadata/METADATA" <<EOF
      Metadata-Version: 2.1
      Name: openvdb
      Version: ${old.version}
      EOF
    '';
  })
)
