{
  xdg.configFile."hypr-host/monitors.conf".text = ''
    monitor = eDP-1, disable
    monitor = desc:AOC Q27G4 2S6Q8XA000610, 2560x1440@144, auto, 1.333333
    monitor = , highres, auto, 1
  '';

  xdg.configFile."hypr-host/input.conf".text = ''
    input {
      sensitivity = -0.9
    }

    device {
      name = dell0a6e:00-04f3:317e-touchpad
      sensitivity = -0.40712694
    }

    device {
      name = blooddesk-virtual-input
      kb_layout = us
      kb_options = altwin:swap_lalt_lwin
    }
  '';
}
