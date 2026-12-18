/* Compile-time SDK conformance probe only. No entry point, API invocation,
   linking, real handle, runtime trust result or acquisition. On a separately
   reviewed existing MSVC+SDK environment use syntax-only /Zs /TC.
   Linux CI uses explicitly fake headers, never a Windows SDK. */
#include <stddef.h>
#include <windows.h>
#include <wintrust.h>
#include <softpub.h>

#if defined(_WIN64) && (defined(_M_X64) || defined(_M_AMD64)) && !defined(_M_ARM64)
#define EXPECT(x86, x64) (x64)
#elif defined(_WIN32) && defined(_M_IX86) && !defined(_WIN64)
#define EXPECT(x86, x64) (x86)
#else
#error unsupported_or_unconfirmed_sdk_target
#endif

#define CHECK(name, expression) typedef char check_##name[(expression) ? 1 : -1]
#define SIZE(type, a, b) CHECK(type##_size, sizeof(type) == EXPECT(a,b))
#define OFF(type, field, a, b) CHECK(type##_##field, offsetof(type,field) == EXPECT(a,b))

CHECK(pointer_width, sizeof(void*) == EXPECT(4,8));
CHECK(dword_width, sizeof(DWORD) == 4);
CHECK(long_width, sizeof(LONG) == 4);
CHECK(long_signed, ((LONG)-1) < 0);
CHECK(wchar_width, sizeof(WCHAR) == 2);
CHECK(guid_size, sizeof(GUID) == 16);
CHECK(handle_width, sizeof(HANDLE) == EXPECT(4,8));
CHECK(ui_none, WTD_UI_NONE == 2);
CHECK(revoke_whole, WTD_REVOKE_WHOLECHAIN == 1);
CHECK(choice_file, WTD_CHOICE_FILE == 1);
CHECK(state_verify, WTD_STATEACTION_VERIFY == 1);
CHECK(state_close, WTD_STATEACTION_CLOSE == 2);
CHECK(cache_only, WTD_CACHE_ONLY_URL_RETRIEVAL == 0x1000);
CHECK(revoke_chain, WTD_REVOCATION_CHECK_CHAIN == 0x40);
CHECK(sig_specific, WSS_VERIFY_SPECIFIC == 1);
CHECK(sig_secondary, WSS_GET_SECONDARY_SIG_COUNT == 2);

SIZE(WINTRUST_FILE_INFO, 16, 32);
OFF(WINTRUST_FILE_INFO, cbStruct, 0, 0);
OFF(WINTRUST_FILE_INFO, pcwszFilePath, 4, 8);
OFF(WINTRUST_FILE_INFO, hFile, 8, 16);
OFF(WINTRUST_FILE_INFO, pgKnownSubject, 12, 24);

SIZE(WINTRUST_SIGNATURE_SETTINGS, 24, 32);
OFF(WINTRUST_SIGNATURE_SETTINGS, cbStruct, 0, 0);
OFF(WINTRUST_SIGNATURE_SETTINGS, dwIndex, 4, 4);
OFF(WINTRUST_SIGNATURE_SETTINGS, dwFlags, 8, 8);
OFF(WINTRUST_SIGNATURE_SETTINGS, cSecondarySigs, 12, 12);
OFF(WINTRUST_SIGNATURE_SETTINGS, dwVerifiedSigIndex, 16, 16);
OFF(WINTRUST_SIGNATURE_SETTINGS, pCryptoPolicy, 20, 24);

SIZE(WINTRUST_DATA, 52, 88);
OFF(WINTRUST_DATA, cbStruct, 0, 0);
OFF(WINTRUST_DATA, pPolicyCallbackData, 4, 8);
OFF(WINTRUST_DATA, pSIPClientData, 8, 16);
OFF(WINTRUST_DATA, dwUIChoice, 12, 24);
OFF(WINTRUST_DATA, fdwRevocationChecks, 16, 28);
OFF(WINTRUST_DATA, dwUnionChoice, 20, 32);
OFF(WINTRUST_DATA, pFile, 24, 40);
OFF(WINTRUST_DATA, dwStateAction, 28, 48);
OFF(WINTRUST_DATA, hWVTStateData, 32, 56);
OFF(WINTRUST_DATA, pwszURLReference, 36, 64);
OFF(WINTRUST_DATA, dwProvFlags, 40, 72);
OFF(WINTRUST_DATA, dwUIContext, 44, 76);
OFF(WINTRUST_DATA, pSignatureSettings, 48, 80);

/* SDK macro initializer shape only: no assertion of the GUID byte value. */
static const GUID action_shape_only = WINTRUST_ACTION_GENERIC_VERIFY_V2;
