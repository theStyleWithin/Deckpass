; The setup program: installs for you only, so it never asks for an administrator.
Unicode true
!include "MUI2.nsh"
Name "Deckpass"
OutFile "${OUT}"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\Deckpass"
SetCompressor /SOLID lzma
ManifestDPIAware true
!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define UNINSTALL "Software\Microsoft\Windows\CurrentVersion\Uninstall\Deckpass"
!define RUNKEY "Software\Microsoft\Windows\CurrentVersion\Run"
!insertmacro MUI_PAGE_LICENSE "${APP}\LICENSE.md"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\Deckpass.exe"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro StopDeckpass
  nsExec::Exec 'taskkill /F /IM Deckpass.exe'
  Sleep 500
!macroend

Section "Deckpass"
  !insertmacro StopDeckpass
  ; an older version's files must not linger beside the new ones
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\python"
  SetOutPath "$INSTDIR"
  File /r "${APP}\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\Deckpass.lnk" "$INSTDIR\Deckpass.exe"
  CreateShortcut "$DESKTOP\Deckpass.lnk" "$INSTDIR\Deckpass.exe"
  WriteRegStr HKCU "${UNINSTALL}" "DisplayName" "Deckpass"
  WriteRegStr HKCU "${UNINSTALL}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTALL}" "DisplayIcon" "$INSTDIR\Deckpass.exe"
  WriteRegStr HKCU "${UNINSTALL}" "Publisher" "theStyleWithin"
  WriteRegStr HKCU "${UNINSTALL}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UNINSTALL}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL}" "NoRepair" 1
  WriteRegDWORD HKCU "${UNINSTALL}" "EstimatedSize" ${KB}
SectionEnd

Section "Uninstall"
  !insertmacro StopDeckpass
  DeleteRegValue HKCU "${RUNKEY}" "Deckpass"
  DeleteRegKey HKCU "${UNINSTALL}"
  Delete "$SMPROGRAMS\Deckpass.lnk"
  Delete "$DESKTOP\Deckpass.lnk"
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\python"
  Delete "$INSTDIR\Deckpass.exe"
  Delete "$INSTDIR\deckpass.png"
  Delete "$INSTDIR\LICENSE.md"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  ; saves are yours: kept unless you say otherwise (and always kept by a silent uninstall)
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Also delete your cafe, journal and other saves? This cannot be undone." /SD IDNO IDNO keep
    RMDir /r "$LOCALAPPDATA\Deckpass"
  keep:
SectionEnd
