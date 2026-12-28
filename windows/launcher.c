/* Deckpass.exe: starts the Python carried beside it, inside this same process, so that Task
 * Manager, the tray and the firewall all say "Deckpass". Arguments are passed straight on. */
#include <windows.h>
#include <stdlib.h>
#include <wchar.h>

typedef int (*py_main)(int, wchar_t **);

/* A program started from Explorer has nowhere to print to. Python insists on somewhere. */
static void give_somewhere_to_print(void)
{
    static const DWORD which[] = {STD_INPUT_HANDLE, STD_OUTPUT_HANDLE, STD_ERROR_HANDLE};
    SECURITY_ATTRIBUTES inherit = {sizeof inherit, NULL, TRUE};
    int i;
    for (i = 0; i < 3; i++) {
        HANDLE held = GetStdHandle(which[i]);
        DWORD flags;
        if (held && held != INVALID_HANDLE_VALUE && GetHandleInformation(held, &flags)
            && GetFileType(held) != FILE_TYPE_UNKNOWN)
            continue;
        SetStdHandle(which[i], CreateFileW(L"NUL", GENERIC_READ | GENERIC_WRITE,
                                           FILE_SHARE_READ | FILE_SHARE_WRITE, &inherit, OPEN_EXISTING, 0, NULL));
    }
}

#define CODE L"import sys, deckpass; deckpass.main()"

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE before, PWSTR line, int show)
{
    static wchar_t exe[32768], python[32768], dll[32768];
    int argc = 0, i, n = 0;
    wchar_t **argv = CommandLineToArgvW(GetCommandLineW(), &argc), **pass, *slash;
    DWORD length = GetModuleFileNameW(NULL, exe, 32768);
    if (!argv || !length || length > 32000)
        return 1;
    wcscpy(python, exe);
    slash = wcsrchr(python, L'\\');
    if (!slash)
        return 1;
    wcscpy(slash, L"\\python");
    swprintf(dll, 32768, L"%ls\\python312.dll", python);

    SetEnvironmentVariableW(L"DECKPASS_EXE", exe);
    give_somewhere_to_print();
    SetDllDirectoryW(python);
    HMODULE library = LoadLibraryExW(dll, NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
    py_main run = library ? (py_main)(void *)GetProcAddress(library, "Py_Main") : NULL;
    if (!run) {
        MessageBoxW(NULL, L"Deckpass is missing some of its files. Please install it again.",
                    L"Deckpass", MB_ICONERROR);
        return 1;
    }
    pass = malloc((argc + 8) * sizeof *pass);
    if (!pass)
        return 1;
    pass[n++] = exe;
    pass[n++] = L"-B";          /* never write beside the program: it is compiled already */
    pass[n++] = L"-X";
    pass[n++] = L"utf8";        /* the same text files as on Linux */
    pass[n++] = L"-c";
    pass[n++] = CODE;
    for (i = 1; i < argc; i++)
        pass[n++] = argv[i];
    pass[n] = NULL;
    return run(n, pass);
}
