// rules.yar
// week 6 yara rules, from the lab sheet's simple rule to more specific ones
import "pe"
import "math"

// the lab sheet's rule: any file containing "http" (matches far too much on purpose)
rule ContainsHTTP
{
    meta:
        description = "lab sheet rule: file contains the text http"
    strings:
        $http = "http"
    condition:
        $http
}

// identifies process monitor: must be a pe file and have product strings in ascii or utf-16
rule Sysinternals_Procmon
{
    meta:
        description = "windows executable carrying process monitor / sysinternals strings"
        author = "alfred osagiede"
    strings:
        $product = "Process Monitor" ascii wide
        $vendor = "Sysinternals" ascii wide nocase
        $author = "Mark Russinovich" ascii wide
    condition:
        uint16(0) == 0x5A4D and uint32(uint32(0x3C)) == 0x00004550 and 2 of them
}

// imports that let a program load code at runtime, common in packers and malware but also in normal software
rule Dynamic_Api_Resolution
{
    meta:
        description = "pe importing LoadLibrary* and GetProcAddress from kernel32"
    condition:
        uint16(0) == 0x5A4D and
        (pe.imports("kernel32.dll", "LoadLibraryA") or pe.imports("kernel32.dll", "LoadLibraryW") or
         pe.imports("kernel32.dll", "LoadLibraryExA") or pe.imports("kernel32.dll", "LoadLibraryExW")) and
        pe.imports("kernel32.dll", "GetProcAddress")
}

// upx renames sections to UPX0 / UPX1
rule UPX_Packed
{
    meta:
        description = "pe packed with upx"
    condition:
        uint16(0) == 0x5A4D and
        for any i in (0..pe.number_of_sections - 1) : (
            pe.sections[i].name == "UPX0" or pe.sections[i].name == "UPX1"
        )
}

// any section that looks compressed or encrypted
rule High_Entropy_Section
{
    meta:
        description = "pe with a section above 7.2 bits per byte"
    condition:
        uint16(0) == 0x5A4D and
        for any i in (0..pe.number_of_sections - 1) : (
            pe.sections[i].raw_data_size > 0 and
            math.entropy(pe.sections[i].raw_data_offset, pe.sections[i].raw_data_size) >= 7.2
        )
}