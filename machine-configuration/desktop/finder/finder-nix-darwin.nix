{
  imports = [ ./nix-store-fsevents-ignore-nix-darwin.nix ];
  system.defaults = {
    finder = {
      AppleShowAllFiles = true;
      QuitMenuItem = true;
      FXRemoveOldTrashItems = true;
    };
    CustomUserPreferences."com.apple.finder".CreateDesktop = false;
  };
}
