{ config, lib, ... }:
let
  cfg = config.services.tubagriffe;
  local = cfg.address == "127.0.0.1";
in
{
  options.services.tubagriffe = with lib; {
    enable = mkEnableOption "Tubagriffe, Griffe-Trainer für die Es-Tuba";

    package = mkOption {
      type = types.package;
      description = "Paket der App.";
    };

    address = mkOption {
      type = types.str;
      default = "127.0.0.1";
      example = "0.0.0.0";
      description = "Adresse, auf der die App lauscht. Die App hat keinen Login.";
    };

    port = mkOption {
      type = types.port;
      default = 8093;
      description = "Port der App.";
    };

    openFirewall = mkOption {
      type = types.bool;
      default = false;
      description = "Port in der Firewall öffnen. Hinter einem Reverse Proxy nicht nötig.";
    };

    dataDir = mkOption {
      type = types.str;
      default = "/var/lib/tubagriffe";
      readOnly = true;
      description = "Ablage der hochgeladenen Stücke, z. B. für Backups.";
    };
  };

  config = lib.mkIf cfg.enable {
    users.users.tubagriffe = {
      isSystemUser = true;
      group = "tubagriffe";
    };
    users.groups.tubagriffe = { };

    systemd.services.tubagriffe = {
      description = "Tubagriffe üben";
      wantedBy = [ "multi-user.target" ];
      after = [ "network.target" ];

      environment = {
        TUBA_HOST = cfg.address;
        TUBA_PORT = toString cfg.port;
        TUBA_DATA = cfg.dataDir;
        HOME = cfg.dataDir;
        PYTHONUNBUFFERED = "1";
      };

      serviceConfig = {
        ExecStart = lib.getExe cfg.package;
        User = "tubagriffe";
        Group = "tubagriffe";
        StateDirectory = "tubagriffe";
        StateDirectoryMode = "0750";
        UMask = "0027";
        Restart = "on-failure";

        # Die Notenerkennung soll andere Dienste nicht ausbremsen
        Nice = 10;

        NoNewPrivileges = true;
        PrivateDevices = true;
        PrivateTmp = true;
        ProtectHome = true;
        ProtectSystem = "strict";
        ProtectKernelTunables = true;
        ProtectControlGroups = true;
        RestrictAddressFamilies = [ "AF_INET" "AF_INET6" "AF_UNIX" ];
      } // lib.optionalAttrs local {
        # Alles läuft lokal, der Dienst braucht keine Verbindung nach außen
        IPAddressDeny = "any";
        IPAddressAllow = "localhost";
      };
    };

    networking.firewall.allowedTCPPorts = lib.mkIf cfg.openFirewall [ cfg.port ];
  };
}
