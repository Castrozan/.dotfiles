{ pkgs, ... }:
{
  services.udev.packages = [
    (pkgs.writeTextFile {
      name = "corne-keyboard-not-joystick-udev-rules";
      destination = "/etc/udev/rules.d/61-corne-keyboard-not-joystick.rules";
      text = ''
        SUBSYSTEM=="input", ENV{ID_INPUT_JOYSTICK}=="1", ATTRS{idVendor}=="55d4", ATTRS{idProduct}=="0461", ENV{ID_INPUT_JOYSTICK}=""
      '';
    })
  ];
}
