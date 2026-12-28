; The portable exe: one file. The first run unpacks it beside itself; later runs start at once.
; Everything, saves included, stays in DeckpassData next to the exe. Nothing is written to Windows.
Unicode true
!include "FileFunc.nsh"
Name "Deckpass"
OutFile "${OUT}"
Icon "${ICON}"
RequestExecutionLevel user
SetCompressor /SOLID lzma
ManifestDPIAware true
CRCCheck off            ; or every start would read the whole file through first
SilentInstall silent

Section
  StrCpy $1 "$EXEDIR\DeckpassData"
  StrCpy $INSTDIR "$1\app-${BUILD}"
  IfFileExists "$INSTDIR\ready" run
    ClearErrors
    CreateDirectory "$INSTDIR"
    SetOutPath "$INSTDIR"
    IfErrors nowhere
    Banner::show /NOUNLOAD "Unpacking Deckpass. Only the first time."
    File /r "${APP}\*.*"
    FileOpen $0 "$INSTDIR\ready" w
    FileClose $0
    Banner::destroy
    IfErrors nowhere
    ; drop the versions this one replaces (never the saves)
    FindFirst $2 $3 "$1\app-*"
    next:
      StrCmp $3 "" done
      StrCmp $3 "app-${BUILD}" +2
        RMDir /r "$1\$3"
      FindNext $2 $3
      Goto next
    done:
      FindClose $2
  run:
    ${GetParameters} $4
    System::Call 'kernel32::SetEnvironmentVariableW(w "DECKPASS_PORTABLE", w "1")'
    System::Call 'kernel32::SetEnvironmentVariableW(w "DECKPASS_HOME", w "$1\saves")'
    SetOutPath "$EXEDIR"
    Exec '"$INSTDIR\Deckpass.exe" $4'
    Return
  nowhere:
    MessageBox MB_ICONSTOP "Deckpass could not unpack here. Move it to a folder you can write to." /SD IDOK
SectionEnd
