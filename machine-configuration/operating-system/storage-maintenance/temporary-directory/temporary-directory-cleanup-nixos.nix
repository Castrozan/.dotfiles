let
  ageIgnoringReads = "bcmBM:10d";
in
{
  systemd.tmpfiles.rules = [ "q /tmp 1777 root root ${ageIgnoringReads}" ];
}
