{
  gtk = {
    enable = true;
    gtk3.extraConfig."gtk-application-prefer-dark-theme" = true;
    gtk4.extraConfig."gtk-application-prefer-dark-theme" = true;
  };

  qt = {
    enable = true;
    platformTheme.name = "qtct";
    style.name = "adwaita-dark";
  };

  dconf.settings."org/gnome/desktop/interface" = {
    font-hinting = "slight";
    gtk-theme = "Yaru-viridian-dark";
    icon-theme = "Yaru-viridian";
    color-scheme = "prefer-dark";
    cursor-size = 24;
  };
}
