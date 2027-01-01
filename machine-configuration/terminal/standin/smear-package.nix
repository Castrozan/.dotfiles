{ blood, fetchFromGitHub, lib }:
let
  jobsLeftToFfmpeg = [
    "aac write"
    "loudnorm"
    "film to hevc: medium"
    "PNG sequence to h264"
    "film to prores"
    "film to vp9"
    "film to h264: medium"
    "film to h264: fast"
    "h264: gif"
    "hevc: gif"
    "graphics to webp"
    "picture to webp, lossless"
  ];

  leaveToFfmpeg = job: ''
    substituteInPlace dropin/rules.blood --replace-fail \
      'job: "${job}", who: .Ours' 'job: "${job}", who: .Theirs'
  '';
in
blood.buildBloodPackage {
  pname = "smear";
  version = "0.1.0";
  src = fetchFromGitHub {
    owner = "alecharmon";
    repo = "smear";
    rev = "00cf6d6bd44d9c11a4b2a7a18e6e2f4f526fbc20";
    hash = "sha256-26p2H4VqoLyq6CQNyjr/kLK5a+4plJ2zM23NTsHTyY8=";
  };
  entry = "dropin";
  patches = [ ./smear-on-blood-0.0.29.patch ];
  doCheck = false;
  postPatch = lib.concatMapStrings leaveToFfmpeg jobsLeftToFfmpeg + ''
    substituteInPlace probe/main.blood --replace-fail \
      'if s.wish != .Ours { if find_other(s)' 'if s.wish == .Theirs { if find_other(s)'
    substituteInPlace probe/main.blood --replace-fail \
      'let a = Ask.read(words)?' 'let a = Ask.read(words)?
    if a.info { fail hand("its description of a file names its own version") }'
  '';
  postInstall = ''
    ln -s smear $out/bin/smear-probe
  '';
}
