#include <Uefi.h>
#include <Protocol/LoadedImage.h>
#include <Protocol/SimpleFileSystem.h>
#include "opd2515-efi-ram-candidate.h"

#ifndef OPD2515_PAYLOAD_PATH
#define OPD2515_PAYLOAD_PATH L"\\EFI\\Armada\\NativeGh184Runtime.img"
#endif

#ifndef OPD2515_DTB_PATH
#define OPD2515_DTB_PATH L"\\EFI\\Armada\\NativeMulti.dtb"
#define OPD2515_DTB_BYTES 110048
#define OPD2515_DTB_RAM_OFFSET 0xe20
#define OPD2515_DTB_CRC 0x821b8e17
#endif

static EFI_STATUS report(EFI_SYSTEM_TABLE *system, CHAR16 *message, EFI_STATUS status)
{
    if (system->ConOut)
        system->ConOut->OutputString(system->ConOut, message);
    return status;
}

static EFI_STATUS hold_result(EFI_SYSTEM_TABLE *system, EFI_STATUS status)
{
    UINTN index;
    EFI_INPUT_KEY key;
    if (system->ConIn && system->ConIn->WaitForKey) {
        while (system->ConIn->ReadKeyStroke(system->ConIn, &key) == EFI_SUCCESS)
            ;
        report(system, L"Press a key to return.\r\n", EFI_SUCCESS);
        system->BootServices->WaitForEvent(1, &system->ConIn->WaitForKey, &index);
        system->ConIn->ReadKeyStroke(system->ConIn, &key);
    }
    return status;
}

static void show_hex(EFI_SYSTEM_TABLE *system, CHAR16 *label, UINT64 value)
{
    static const CHAR16 digits[] = L"0123456789ABCDEF";
    CHAR16 code[] = L"0x0000000000000000\r\n";
    for (UINTN i = 0; i < 16; i++)
        code[17 - i] = digits[(value >> (4 * i)) & 0xf];
    report(system, label, EFI_SUCCESS);
    report(system, code, EFI_SUCCESS);
}

static UINT32 le32(const UINT8 *p)
{
    return (UINT32)p[0] | (UINT32)p[1] << 8 | (UINT32)p[2] << 16 | (UINT32)p[3] << 24;
}

static UINT64 le64(const UINT8 *p)
{
    return le32(p) | (UINT64)le32(p + 4) << 32;
}

static UINT32 be32(const UINT8 *p)
{
    return (UINT32)p[0] << 24 | (UINT32)p[1] << 16 | (UINT32)p[2] << 8 | p[3];
}

static EFI_STATUS read_exact(EFI_FILE_PROTOCOL *file, UINTN size, void *buffer)
{
    UINTN got = size;
    EFI_STATUS status = file->Read(file, &got, buffer);
    return !EFI_ERROR(status) && got != size ? EFI_LOAD_ERROR : status;
}

#ifdef OPD2515_RADIO_INITRD
#include "radio-initrd.h"
#endif

static void store_be64(UINT8 *dst, UINT64 value)
{
    for (UINTN i = 0; i < 8; i++)
        dst[i] = (UINT8)(value >> (56 - 8 * i));
}

static EFI_STATUS verify_loaded_kernel(EFI_BOOT_SERVICES *boot, EFI_FILE_PROTOCOL *file,
                                       EFI_PHYSICAL_ADDRESS addr, UINTN payload_size,
                                       UINTN resident_size)
{
    UINT8 *buffer = (void *)(UINTN)addr;
    EFI_STATUS status = file->SetPosition(file, 4096);
    if (EFI_ERROR(status))
        return status;

    for (UINTN offset = 0; offset < payload_size;) {
        UINTN chunk = payload_size - offset;
        if (chunk > 1024 * 1024)
            chunk = 1024 * 1024;
        status = read_exact(file, chunk, buffer + offset);
        if (EFI_ERROR(status))
            return status;
        offset += chunk;
    }

    UINT32 crc;
    status = boot->CalculateCrc32(buffer, payload_size, &crc);
    if (EFI_ERROR(status))
        return status;
    if (crc != OPD2515_PAYLOAD_CRC)
        return EFI_CRC_ERROR;
    boot->SetMem(buffer + payload_size, resident_size - payload_size, 0);
    return EFI_SUCCESS;
}

extern BOOLEAN opd_identity(UINT64 addr);
extern void __attribute__((noreturn)) opd_native_enter(UINT64 entry, UINT64 fdt);
extern const UINT8 opd_native_enter_end[];


#include "opd2515-native-multi-ranges.h"


/*
 * GpuRamMap.bin SHA256 8141109a98d29df7d6c8ac3d626171e345957846575138226a6a3287c6c7fb2b.
 * Intersections with original ColorOS RAM, minus the vendor and native
 * fixed reservations and the ranges already supplied by NativeGpuMon.
 */
static const struct { UINT64 start, end; } audited_boot_ram[] = {
    {0xa7000000ULL, 0xa7601000ULL},
    {0xa7602000ULL, 0xa7605000ULL},
    {0xa760d000ULL, 0xa764d000ULL},
    {0xa7659000ULL, 0xa7f00000ULL},
    {0xa7f08000ULL, 0xa8000000ULL},
    {0xcf0ac000ULL, 0xcf508000ULL},
    {0xcf5c6000ULL, 0xcf76f000ULL},
    {0xcf7b6000ULL, 0xd0791000ULL},
    {0xd07b2000ULL, 0xd0895000ULL},
    {0xd08a6000ULL, 0xd1ce5000ULL},
    {0xd1cf4000ULL, 0xd1d91000ULL},
    {0xd1d99000ULL, 0xd45fa000ULL},
    {0xd4603000ULL, 0xd4665000ULL},
    {0xd4677000ULL, 0xd4997000ULL},
    {0xd499b000ULL, 0xd4b27000ULL},
    {0xd4b9f000ULL, 0xd4e23000ULL},
    {0xd5100000ULL, 0xd63d0000ULL},
};

static BOOLEAN boot_ram_available(EFI_MEMORY_DESCRIPTOR *map, UINTN len,
                                  UINTN stride, UINT64 start, UINT64 end)
{
    UINT64 next = start;

    /*
     * Require complete coverage using the current memory map. Linux only sees
     * the resulting FDT after ExitBootServices succeeds.
     */
    while (next < end) {
        UINT64 last = next;
        for (UINTN off = 0; off < len; off += stride) {
            EFI_MEMORY_DESCRIPTOR *d = (void *)((UINT8 *)map + off);
            if (d->PhysicalStart > next)
                continue;
            UINT64 desc_end = d->PhysicalStart + d->NumberOfPages * EFI_PAGE_SIZE;
            if (desc_end <= next)
                continue;
            if ((d->Type != EfiBootServicesCode && d->Type != EfiBootServicesData &&
                 d->Type != EfiConventionalMemory) ||
                !(d->Attribute & EFI_MEMORY_WB) ||
                (d->Attribute & (EFI_MEMORY_RUNTIME | 0x20000ULL | 0x40000ULL | 0x2000ULL)))
                return FALSE;
            last = desc_end;
            break;
        }
        if (last == next)
            return FALSE;
        next = last;
    }
    return TRUE;
}

static EFI_STATUS fill_final_ram(UINT8 *fdt, EFI_MEMORY_DESCRIPTOR *map,
                                 UINTN len, UINTN stride, UINT64 entry,
                                 UINT64 loaded_bytes)
{
    UINT8 *reg = fdt + OPD2515_DTB_RAM_OFFSET;
    UINTN count = 1;
    BOOLEAN allocation_found = FALSE;

    if (stride < sizeof(*map) || len % stride)
        return EFI_COMPROMISED_DATA;

    store_be64(reg, entry);
    store_be64(reg + 8, loaded_bytes);
    for (UINTN i = 16; i < 32 * 16; i++)
        reg[i] = 0;

    for (UINTN off = 0; off < len; off += stride) {
        EFI_MEMORY_DESCRIPTOR *d = (void *)((UINT8 *)map + off);
        UINT64 start = d->PhysicalStart;
        if (d->NumberOfPages > (~(UINT64)0 - start) / EFI_PAGE_SIZE)
            return EFI_COMPROMISED_DATA;
        UINT64 end = start + d->NumberOfPages * EFI_PAGE_SIZE;

        if (d->Type == EfiLoaderData && start <= entry && end >= entry + loaded_bytes &&
            !(d->Attribute & (EFI_MEMORY_RUNTIME | 0x40000ULL)))
            allocation_found = TRUE;
        if (d->Type != EfiConventionalMemory ||
            d->Attribute & (EFI_MEMORY_RUNTIME | 0x40000ULL))
            continue;
        if (start < entry + loaded_bytes && entry < end)
            return EFI_COMPROMISED_DATA;

        for (UINTN k = 0; k < sizeof(multi_ram) / sizeof(multi_ram[0]); k++) {
            UINT64 lo = start > multi_ram[k].start ? start : multi_ram[k].start;
            UINT64 hi = end < multi_ram[k].end ? end : multi_ram[k].end;
            if (lo >= hi)
                continue;
            if (count >= 32 || (lo | hi) & (EFI_PAGE_SIZE - 1))
                return EFI_COMPROMISED_DATA;
            store_be64(reg + count * 16, lo);
            store_be64(reg + count * 16 + 8, hi - lo);
            count++;
        }
    }

    if (!allocation_found || count <= 1)
        return EFI_NOT_READY;

    for (UINTN k = 0; k < sizeof(audited_boot_ram) / sizeof(audited_boot_ram[0]) &&
                    count < 32; k++) {
        UINT64 start = audited_boot_ram[k].start;
        UINT64 end = audited_boot_ram[k].end;
        if (!boot_ram_available(map, len, stride, start, end))
            continue;
        store_be64(reg + count * 16, start);
        store_be64(reg + count * 16 + 8, end - start);
        count++;
    }
    return EFI_SUCCESS;
}


/*
 * OPD2515 xbl_config_a/b qcom,uefimem DTB:
 * SHA256 17bf54f474c40996de2a0484ee1dc4661bb04e3ca06a9b30d4853347c7db7c7e.
 * The Kernel region is staging memory. OpenABL likewise releases it with
 * FreePages once its image is ready.
 */
#define XBL_KERNEL_BASE  0xa8000000ULL
#define XBL_KERNEL_BYTES 0x10000000ULL
#define XBL_KERNEL_PAGES (XBL_KERNEL_BYTES / EFI_PAGE_SIZE)
#define XBL_KERNEL_END   (XBL_KERNEL_BASE + XBL_KERNEL_BYTES)

static BOOLEAN kernel_staging_type(EFI_MEMORY_DESCRIPTOR *map, UINTN len,
                                   UINTN stride, UINT32 type)
{
    if (stride < sizeof(*map) || len % stride)
        return FALSE;
    for (UINTN off = 0; off < len; off += stride) {
        EFI_MEMORY_DESCRIPTOR *d = (void *)((UINT8 *)map + off);
        if (d->Type != type || d->PhysicalStart != XBL_KERNEL_BASE ||
            d->NumberOfPages != XBL_KERNEL_PAGES)
            continue;
        return (d->Attribute & EFI_MEMORY_WB) &&
               !(d->Attribute & (EFI_MEMORY_RUNTIME | 0x20000ULL | 0x40000ULL | 0x2000ULL));
    }
    return FALSE;
}


/* Use the RAM-probed intersection of the Qualcomm DRAM bank and the
 * portion of stock System RAM without a stock child reservation.
 * Reject any descriptor that covers this interval on the current boot.
 */
static EFI_STATUS add_ram_span(UINT8 *reg, EFI_MEMORY_DESCRIPTOR *map,
                                UINTN len, UINTN stride, UINT64 base, UINT64 end)
{
    for (UINTN off = 0; off < len; off += stride) {
        EFI_MEMORY_DESCRIPTOR *d = (void *)((UINT8 *)map + off);
        UINT64 limit = d->PhysicalStart + d->NumberOfPages * EFI_PAGE_SIZE;
        if (d->PhysicalStart < end && base < limit)
            return EFI_NOT_READY;
    }
    for (UINTN i = 1; i < 32; i++) {
        if (be32(reg + i * 16 + 8) || be32(reg + i * 16 + 12))
            continue;
        store_be64(reg + i * 16, base);
        store_be64(reg + i * 16 + 8, end - base);
        return EFI_SUCCESS;
    }
    return EFI_OUT_OF_RESOURCES;
}

static EFI_STATUS add_ram_spans(UINT8 *reg, EFI_MEMORY_DESCRIPTOR *map,
                                 UINTN len, UINTN stride)
{
    EFI_STATUS status = add_ram_span(reg, map, len, stride,
                                     0xe1b50000ULL, 0xeb800000ULL);
    if (EFI_ERROR(status))
        return status;
    /* Stock System RAM, within Qualcomm DRAM, below XBL PIL_Reserved. */
    return add_ram_span(reg, map, len, stride, 0x82800000ULL, 0x8a800000ULL);
}

static EFI_STATUS fill_ram_with_staging(UINT8 *fdt, EFI_MEMORY_DESCRIPTOR *map,
                                       UINTN len, UINTN stride, UINT64 entry,
                                       UINT64 loaded_bytes, BOOLEAN released)
{
    EFI_STATUS status = fill_final_ram(fdt, map, len, stride, entry, loaded_bytes);
    if (EFI_ERROR(status))
        return status;
    if (!released)
        return add_ram_spans(fdt + OPD2515_DTB_RAM_OFFSET, map, len, stride);
    if (!kernel_staging_type(map, len, stride, EfiConventionalMemory))
        return EFI_NOT_READY;

    UINT8 *reg = fdt + OPD2515_DTB_RAM_OFFSET;
    for (UINTN i = 1; i < 32; i++) {
        if (be32(reg + i * 16 + 8) || be32(reg + i * 16 + 12))
            continue;
        store_be64(reg + i * 16, XBL_KERNEL_BASE);
        store_be64(reg + i * 16 + 8, XBL_KERNEL_BYTES);
        return add_ram_spans(reg, map, len, stride);
    }
    return EFI_OUT_OF_RESOURCES;
}

static EFI_STATUS boot_native(EFI_SYSTEM_TABLE *system, EFI_HANDLE image,
                              UINT64 entry, UINT64 fdt, UINTN loaded_bytes,
                              EFI_MEMORY_DESCRIPTOR *map, UINTN capacity)
{
    UINT64 trampoline = (UINT64)(UINTN)opd_native_enter;
    UINT64 trampoline_end = (UINT64)(UINTN)opd_native_enter_end - 1;
    if (!opd_identity(trampoline) || !opd_identity(trampoline_end))
        return EFI_UNSUPPORTED;
    for (UINTN off = 0; off < loaded_bytes; off += EFI_PAGE_SIZE) {
        if (!opd_identity(entry + off))
            return EFI_UNSUPPORTED;
    }
    report(system, L"RAM low kernel: entering Linux after ExitBootServices." L"\r\n", EFI_SUCCESS);
    system->BootServices->Stall(2000000);
    for (UINTN off = 0; off < loaded_bytes; off += 16)
        __asm__ volatile("dc cvac, %0" :: "r"(entry + off) : "memory");
    __asm__ volatile("dsb sy" ::: "memory");

    EFI_BOOT_SERVICES *boot = system->BootServices;
    UINTN len = capacity, key, stride;
    UINT32 ver;
    EFI_STATUS status = boot->GetMemoryMap(&len, map, &key, &stride, &ver);
    if (EFI_ERROR(status))
        return status;

    BOOLEAN released = FALSE;
    if ((entry >= XBL_KERNEL_END || entry + loaded_bytes <= XBL_KERNEL_BASE) &&
        kernel_staging_type(map, len, stride, EfiReservedMemoryType)) {
        status = boot->FreePages(XBL_KERNEL_BASE, XBL_KERNEL_PAGES);
        released = !EFI_ERROR(status);
        if (!released)
            show_hex(system, L"XBL kernel staging release failed: ", status);
        len = capacity;
        status = boot->GetMemoryMap(&len, map, &key, &stride, &ver);
        if (!released && EFI_ERROR(status))
            return status;
        if (released) {
            if (!EFI_ERROR(status))
                status = fill_ram_with_staging((void *)(UINTN)fdt, map, len, stride,
                                               entry, loaded_bytes, TRUE);
            if (EFI_ERROR(status)) {
                EFI_PHYSICAL_ADDRESS base = XBL_KERNEL_BASE;
                status = boot->AllocatePages(AllocateAddress, EfiReservedMemoryType,
                                             XBL_KERNEL_PAGES, &base);
                if (EFI_ERROR(status))
                    for (;;)
                        __asm__ volatile("wfe");
                released = FALSE;
                len = capacity;
                status = boot->GetMemoryMap(&len, map, &key, &stride, &ver);
                if (EFI_ERROR(status))
                    return status;
            }
        }
    }
    status = fill_ram_with_staging((void *)(UINTN)fdt, map, len, stride, entry,
                                   loaded_bytes, released);
    if (EFI_ERROR(status))
        return status;
    for (UINTN off = 0; off < 32 * 16; off += 16)
        __asm__ volatile("dc cvac, %0" :: "r"(fdt + OPD2515_DTB_RAM_OFFSET + off) : "memory");
    __asm__ volatile("dsb sy" ::: "memory");
    status = boot->ExitBootServices(image, key);
    if (status == EFI_INVALID_PARAMETER) {
        len = capacity;
        status = boot->GetMemoryMap(&len, map, &key, &stride, &ver);
        if (!EFI_ERROR(status))
            status = fill_ram_with_staging((void *)(UINTN)fdt, map, len, stride, entry,
                                           loaded_bytes, released);
        if (!EFI_ERROR(status)) {
            for (UINTN off = 0; off < 32 * 16; off += 16)
                __asm__ volatile("dc cvac, %0" :: "r"(fdt + OPD2515_DTB_RAM_OFFSET + off) : "memory");
            __asm__ volatile("dsb sy" ::: "memory");
            status = boot->ExitBootServices(image, key);
        }
    }
    /* Boot services may be partly shut down even on error. */
    if (EFI_ERROR(status))
        for (;;)
            __asm__ volatile("wfe");
    opd_native_enter(entry, fdt);
}

static EFI_STATUS try_kernel_window(EFI_SYSTEM_TABLE *system, EFI_HANDLE image,
                                    EFI_FILE_PROTOCOL *root, EFI_FILE_PROTOCOL *kernel,
                                    UINTN payload_size, UINT64 image_size, UINT8 *dtb)
{
    EFI_BOOT_SERVICES *boot = system->BootServices;
    EFI_MEMORY_DESCRIPTOR *map = NULL;
    UINTN size = 0, key, stride;
    UINT32 version;
    UINTN kernel_pages = EFI_SIZE_TO_PAGES(image_size);
    UINTN dtb_pages = EFI_SIZE_TO_PAGES(OPD2515_DTB_BYTES);
    UINTN pages = kernel_pages + dtb_pages;
#ifdef OPD2515_RADIO_INITRD
    UINTN radio_capacity;
    EFI_STATUS radio_status = radio_archive_capacity(root, &radio_capacity);
    show_hex(system, L"Radio firmware preflight status: ", radio_status);
    if (EFI_ERROR(radio_status))
        return radio_status;
    pages += EFI_SIZE_TO_PAGES(radio_capacity);
#else
    (void)root;
#endif
    UINT64 needed = (UINT64)pages * EFI_PAGE_SIZE;
    const UINT64 alignment = 2ULL * 1024 * 1024;
    EFI_STATUS status = boot->GetMemoryMap(&size, NULL, &key, &stride, &version);

    if (status != EFI_BUFFER_TOO_SMALL || size > 1024 * 1024)
        return EFI_LOAD_ERROR;
    size += 65536;
    UINTN capacity = size;
    status = boot->AllocatePool(EfiLoaderData, size, (void **)&map);
    if (EFI_ERROR(status))
        return status;
    status = boot->GetMemoryMap(&size, map, &key, &stride, &version);
    if (EFI_ERROR(status))
        goto done;
    if (stride < sizeof(*map) || size % stride) {
        status = EFI_COMPROMISED_DATA;
        goto done;
    }

    status = EFI_NOT_FOUND;
    for (UINTN off = 0; off < size; off += stride) {
        EFI_MEMORY_DESCRIPTOR *d = (void *)((UINT8 *)map + off);
        if (d->Type != EfiConventionalMemory ||
            d->Attribute & (EFI_MEMORY_RUNTIME | 0x40000ULL) ||
            d->NumberOfPages > (~(UINT64)0 - d->PhysicalStart) / EFI_PAGE_SIZE)
            continue;
        UINT64 end = d->PhysicalStart + d->NumberOfPages * EFI_PAGE_SIZE;
        for (UINTN i = 0; i < sizeof(ram) / sizeof(ram[0]); i++) {
            UINT64 lo = ram[i].start > d->PhysicalStart ? ram[i].start : d->PhysicalStart;
            UINT64 hi = ram[i].end < end ? ram[i].end : end;
            /* Only this source/board-RAM intersection was audited for the base DTB. */
            if (lo < 0xbbd40000ULL)
                lo = 0xbbd40000ULL;
            if (hi > 0xcf0a3000ULL)
                hi = 0xcf0a3000ULL;
            if (hi <= lo)
                continue;
            EFI_PHYSICAL_ADDRESS addr = (lo + alignment - 1) & ~(alignment - 1);
            if (addr < lo || addr >= hi || needed > hi - addr)
                continue;
            if (EFI_ERROR(boot->AllocatePages(AllocateAddress, EfiLoaderData, pages, &addr)))
                continue;
            status = verify_loaded_kernel(boot, kernel, addr, payload_size, kernel_pages * EFI_PAGE_SIZE);
            show_hex(system, L"Kernel copy and CRC status: ", status);
            if (!EFI_ERROR(status)) {
                /* Offset is valid only for the full-DTB CRC checked below. */
                store_be64(dtb + OPD2515_DTB_RAM_OFFSET, lo);
                store_be64(dtb + OPD2515_DTB_RAM_OFFSET + 8, hi - lo);
                show_hex(system, L"Draft DTB RAM start: ", lo);
                show_hex(system, L"Draft DTB RAM bytes: ", hi - lo);
                EFI_PHYSICAL_ADDRESS fdt = addr + kernel_pages * EFI_PAGE_SIZE;
                if ((fdt >> 21) != ((fdt + OPD2515_DTB_BYTES - 1) >> 21)) {
                    status = EFI_UNSUPPORTED;
                } else {
#ifdef OPD2515_RADIO_INITRD
                    EFI_PHYSICAL_ADDRESS initrd = fdt + dtb_pages * EFI_PAGE_SIZE;
                    UINTN radio_used;
                    status = build_radio_initrd(root, (UINT8 *)(UINTN)initrd,
                                                radio_capacity, &radio_used);
                    show_hex(system, L"Radio firmware archive status: ", status);
                    if (!EFI_ERROR(status)) {
                        store_be64(dtb + OPD2515_DTB_INITRD_START, initrd);
                        store_be64(dtb + OPD2515_DTB_INITRD_END, initrd + radio_used);
                    }
#endif
                    if (!EFI_ERROR(status)) {
                        boot->CopyMem((void *)(UINTN)fdt, dtb, OPD2515_DTB_BYTES);
                        status = boot_native(system, image, addr, fdt, needed, map, capacity);
                    }
                }
                show_hex(system, L"Native handoff preparation status: ", status);
            }
            EFI_STATUS release = boot->FreePages(addr, pages);
            if (!EFI_ERROR(status))
                status = release;
            show_hex(system, L"Trial kernel allocation: ", addr);
            show_hex(system, L"Trial allocation release status: ", release);
            goto done;
        }
    }
done:
    boot->FreePool(map);
    return status;
}

EFI_STATUS EFIAPI efi_main(EFI_HANDLE image, EFI_SYSTEM_TABLE *system)
{
    EFI_BOOT_SERVICES *boot = system->BootServices;
    EFI_GUID image_guid = EFI_LOADED_IMAGE_PROTOCOL_GUID;
    EFI_GUID fs_guid = EFI_SIMPLE_FILE_SYSTEM_PROTOCOL_GUID;
    EFI_LOADED_IMAGE_PROTOCOL *loaded = NULL;
    EFI_SIMPLE_FILE_SYSTEM_PROTOCOL *fs = NULL;
    EFI_FILE_PROTOCOL *root = NULL, *file = NULL;
    EFI_FILE_PROTOCOL *kernel = NULL;
    UINT8 *dtb = NULL;
    UINT8 header[64];
    UINT64 image_size;
    EFI_STATUS status = boot->HandleProtocol(image, &image_guid, (void **)&loaded);
    if (EFI_ERROR(status))
        goto done;
    if (!loaded || !loaded->DeviceHandle) {
        status = EFI_NOT_FOUND;
        goto done;
    }
    status = boot->HandleProtocol(loaded->DeviceHandle, &fs_guid, (void **)&fs);
    if (EFI_ERROR(status))
        goto done;
    status = fs->OpenVolume(fs, &root);
    if (EFI_ERROR(status))
        goto done;
    status = root->Open(root, &file, OPD2515_PAYLOAD_PATH, EFI_FILE_MODE_READ, 0);
    if (EFI_ERROR(status))
        goto done;
    status = read_exact(file, sizeof(header), header);
    if (EFI_ERROR(status))
        goto done;
    UINT32 payload_size = le32(header + 8);
    if (le32(header) != 0x52444e41 || le32(header + 4) != 0x2144494f ||
        le32(header + 40) != 4 || le32(header + 20) != 1584 ||
        le32(header + 12) || payload_size < sizeof(header)) {
        status = EFI_UNSUPPORTED;
        goto done;
    }
    status = file->SetPosition(file, 4096);
    if (!EFI_ERROR(status))
        status = read_exact(file, sizeof(header), header);
    if (EFI_ERROR(status))
        goto done;
    image_size = le64(header + 16);
    if (le32(header + 56) != 0x644d5241 || le64(header + 8) != 0 ||
        image_size < payload_size || image_size > 512ULL * 1024 * 1024 ||
        le64(header + 24) & 1) {
        status = EFI_UNSUPPORTED;
        goto done;
    }
    status = file->SetPosition(file, 4096ULL + payload_size - 1);
    if (!EFI_ERROR(status))
        status = read_exact(file, 1, header);
    if (EFI_ERROR(status))
        goto done;
    kernel = file;
    file = NULL;
    show_hex(system, L"ARM64 payload bytes: ", payload_size);
    show_hex(system, L"ARM64 in-memory bytes: ", image_size);

    status = root->Open(root, &file, OPD2515_DTB_PATH, EFI_FILE_MODE_READ, 0);
    if (EFI_ERROR(status))
        goto done;
    status = read_exact(file, 40, header);
    if (EFI_ERROR(status))
        goto done;
    UINT32 dtb_size = be32(header + 4);
    if (be32(header) != 0xd00dfeed || dtb_size < 40 || dtb_size > 2 * 1024 * 1024) {
        status = EFI_COMPROMISED_DATA;
        goto done;
    }
    status = file->SetPosition(file, dtb_size - 1);
    if (!EFI_ERROR(status))
        status = read_exact(file, 1, header);
    if (EFI_ERROR(status))
        goto done;
    show_hex(system, L"Base DTB header bytes: ", dtb_size);
    if (dtb_size != OPD2515_DTB_BYTES) {
        status = EFI_COMPROMISED_DATA;
        goto done;
    }
    status = boot->AllocatePool(EfiLoaderData, dtb_size, (void **)&dtb);
    if (EFI_ERROR(status))
        goto done;
    status = file->SetPosition(file, 0);
    if (!EFI_ERROR(status))
        status = read_exact(file, dtb_size, dtb);
    if (EFI_ERROR(status))
        goto done;
    UINT32 dtb_crc;
    status = boot->CalculateCrc32(dtb, dtb_size, &dtb_crc);
    if (EFI_ERROR(status))
        goto done;
    if (dtb_crc != OPD2515_DTB_CRC) {
        status = EFI_CRC_ERROR;
        goto done;
    }
    status = try_kernel_window(system, image, root, kernel, payload_size, image_size, dtb);
done:
    if (dtb)
        boot->FreePool(dtb);
    if (kernel)
        kernel->Close(kernel);
    if (file)
        file->Close(file);
    if (root)
        root->Close(root);
    show_hex(system, L"Native preflight status: ", status);
    report(system, L"Native handoff stopped before execution.\r\n", status);
    return hold_result(system, status);
}
