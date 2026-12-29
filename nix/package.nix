{ lib, python3, runCommand, makeWrapper, homr }:
let
  python = python3.withPackages (p: [ p.pillow p.pypdfium2 ]);
  src = lib.fileset.toSource {
    root = ../.;
    fileset = lib.fileset.unions [ ../server ../web ../tests ];
  };
in
runCommand "tubagriffe" {
  nativeBuildInputs = [ makeWrapper ];
  meta.mainProgram = "tubagriffe";
} ''
  ${python}/bin/python -B ${src}/tests/test_server.py

  mkdir -p $out/share/tubagriffe
  cp -r ${src}/server ${src}/web $out/share/tubagriffe/
  makeWrapper ${python}/bin/python $out/bin/tubagriffe \
    --add-flags "-B $out/share/tubagriffe/server/server.py" \
    --set-default TUBA_HOMR ${lib.getExe homr}
''
