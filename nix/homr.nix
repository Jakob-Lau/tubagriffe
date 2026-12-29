# Notenerkennung, https://github.com/liebharc/homr (AGPL-3.0)
# homr lädt seine Modelle sonst beim ersten Start nach, hier sind sie fest eingebaut.
{ lib, python3Packages, fetchurl, unzip }:
let
  models = lib.mapAttrs (name: m: m // {
    zip = fetchurl {
      url = "https://github.com/liebharc/homr/releases/download/onnx_checkpoints/${name}.zip";
      inherit (m) hash;
    };
  }) {
    "numbers_v1" = { dir = "number_recognition"; hash = "sha256-nhEEE0lDYL4z2xZTpAPfkAhfLPPnPms0z6dRn90CdHM="; };
    "segnet_308-3296ccd40960f90ca6ab9c035cca945675d30a0f" = { dir = "segmentation"; hash = "sha256-HUJ3NUqDl6aDDvEnkjLm2YnC0lS3RRUl5T/z03VLH3A="; };
    "staff_pieces_h1-165e413e0edb2d8d2486e2bface8f345e6641ec9" = { dir = "staff_relations"; hash = "sha256-+rM2T5jLFhynu71K1x8HcLA4uSoxmp/dRgTDx0XjTrM="; };
    "staff_relations_pdmx2-cc40992a36690003f7ed2bebe197016f19242fa6" = { dir = "staff_relations"; hash = "sha256-1mHExbAdWeWnpi1dL26Fyln1EfdSgD/Mu3HsH9xjcDQ="; };
    "decoder_pytorch_model_617-b37c78a93962ecd3b4d64c17c1e4e9452e695497" = { dir = "transformer"; hash = "sha256-kt5o6eXIMWTiPGW44H9qzjzI34bqwmY1vO7tfmozyXg="; };
    "encoder_pytorch_model_617-b37c78a93962ecd3b4d64c17c1e4e9452e695497" = { dir = "transformer"; hash = "sha256-eIpaEoNqTsZQzhAD+ATKm87f73SKJzG65AP9e+lQz4k="; };
  };
in
python3Packages.buildPythonApplication rec {
  pname = "homr";
  version = "1.0.0";
  format = "wheel";

  src = python3Packages.fetchPypi {
    inherit pname version format;
    dist = "py3";
    python = "py3";
    sha256 = "99085af8454d4e5dcc942feb6b1dbb937b79a0f133f478d12e81ae226548d54b";
  };

  nativeBuildInputs = [ unzip ];

  # .92 ist nur die Paket-Revision auf PyPI, nixpkgs führt dieselbe Version als 4.13.0
  pythonRelaxDeps = [ "opencv-python-headless" ];

  dependencies = with python3Packages; [
    numpy
    onnxruntime
    opencv-python-headless
    pillow
    pypdfium2
    rapidocr
    requests
    types-pillow
    typing-extensions
  ];

  postInstall = lib.concatStrings (lib.mapAttrsToList (_: m: ''
    unzip -q ${m.zip} -d $out/${python3Packages.python.sitePackages}/homr/${m.dir}
  '') models);

  pythonImportsCheck = [ "homr.main" ];

  meta = {
    description = "Optical music recognition from pictures to MusicXML";
    homepage = "https://github.com/liebharc/homr";
    license = lib.licenses.agpl3Only;
    mainProgram = "homr";
  };
}
