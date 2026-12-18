
name: Build ViraMusic APK

on:
  workflow_dispatch:
  push:
    branches:
      - main

jobs:
  build:
    name: Build Android APK
    runs-on: ubuntu-latest

    steps:
      - name: Checkout repository
        uses: actions/checkout@v5

      - name: Build APK with Buildozer
        uses: ArtemSBulgakov/buildozer-action@v1
        id: buildozer
        with:
          workdir: .
          buildozer_version: stable

      - name: Upload ViraMusic APK
        uses: actions/upload-artifact@v4
        with:
          name: ViraMusic-APK
          path: ${{ steps.buildozer.outputs.filename }}
          if-no-files-found: error
