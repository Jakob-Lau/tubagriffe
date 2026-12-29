{
  description = "Tubagriffe üben: Griffe-Trainer für die Es-Tuba mit Notenerkennung";

  inputs.nixpkgs.url = "nixpkgs/nixos-26.11";

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
    in
    {
      packages.${system} = rec {
        homr = pkgs.callPackage ./nix/homr.nix { };
        tubagriffe = pkgs.callPackage ./nix/package.nix { inherit homr; };
        default = tubagriffe;
      };

      # nimmt das Paket aus diesem Flake, unabhängig von den Overlays des Systems
      nixosModules.default = { lib, pkgs, ... }: {
        imports = [ ./nix/module.nix ];
        services.tubagriffe.package = lib.mkDefault self.packages.${pkgs.stdenv.hostPlatform.system}.default;
      };

      checks.${system} = {
        inherit (self.packages.${system}) tubagriffe;
      };
    };
}
