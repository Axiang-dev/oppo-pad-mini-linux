/* SPDX-License-Identifier: GPL-2.0-only */
#include "radio-newc.h"

static const struct {
    CHAR16 *source;
    const char *target;
    UINT64 min_size, max_size;
} radio_firmware[] = {
    {L"\\EFI\\Armada\\Radio-qupv3fw.elf", "lib/firmware/qcom/opd2515/qupv3fw.elf", 65536, 65536},
    {L"\\EFI\\Armada\\Radio-ornbcscal10.b11", "lib/firmware/qca/ornbcscal10.b11", 1, 64 * 1024},
    {L"\\EFI\\Armada\\Radio-ornbcscal10.bin", "lib/firmware/qca/ornbcscal10.bin", 1, 64 * 1024},
    {L"\\EFI\\Armada\\Radio-ornbtfw10.tlv", "lib/firmware/qca/ornbtfw10.tlv", 1, 512 * 1024},
    {L"\\EFI\\Armada\\Radio-ornnv10.bin", "lib/firmware/qca/ornnv10.bin", 1, 64 * 1024},
};

#define RADIO_FILE_COUNT (sizeof(radio_firmware) / sizeof(radio_firmware[0]))

static EFI_STATUS open_radio_firmware(EFI_FILE_PROTOCOL *root, UINTN index,
                                      EFI_FILE_PROTOCOL **file, UINT64 *size)
{
    EFI_STATUS status = root->Open(root, file, radio_firmware[index].source, EFI_FILE_MODE_READ, 0);
    if (EFI_ERROR(status))
        return status;
    status = (*file)->SetPosition(*file, ~(UINT64)0);
    if (!EFI_ERROR(status))
        status = (*file)->GetPosition(*file, size);
    if (!EFI_ERROR(status) &&
        (*size < radio_firmware[index].min_size || *size > radio_firmware[index].max_size))
        status = EFI_BAD_BUFFER_SIZE;
    if (!EFI_ERROR(status))
        status = (*file)->SetPosition(*file, 0);
    if (EFI_ERROR(status))
        (*file)->Close(*file);
    return status;
}

static EFI_STATUS radio_archive_capacity(EFI_FILE_PROTOCOL *root, UINTN *capacity)
{
    /* The fixed newc headers, paths and padding fit in one page. */
    *capacity = EFI_PAGE_SIZE;
    for (UINTN i = 0; i < RADIO_FILE_COUNT; i++) {
        EFI_FILE_PROTOCOL *file;
        UINT64 size;
        EFI_STATUS status = open_radio_firmware(root, i, &file, &size);
        if (EFI_ERROR(status))
            return status;
        file->Close(file);
        *capacity += (UINTN)size;
    }
    return EFI_SUCCESS;
}

static EFI_STATUS build_radio_initrd(EFI_FILE_PROTOCOL *root, UINT8 *data,
                                    UINTN capacity, UINTN *used)
{
    static const char *dirs[] = {
        "lib", "lib/firmware", "lib/firmware/qcom", "lib/firmware/qcom/opd2515", "lib/firmware/qca",
    };
    struct newc_archive archive = {data, capacity, 0, 0};
    for (UINTN i = 0; i < sizeof(dirs) / sizeof(dirs[0]); i++)
        if (!newc_member(&archive, dirs[i], 0040755, 0))
            return EFI_OUT_OF_RESOURCES;
    for (UINTN i = 0; i < RADIO_FILE_COUNT; i++) {
        EFI_FILE_PROTOCOL *file;
        UINT64 size;
        EFI_STATUS status = open_radio_firmware(root, i, &file, &size);
        if (EFI_ERROR(status))
            return status;
        UINT8 *destination = newc_member(&archive, radio_firmware[i].target, 0100644, (UINT32)size);
        status = destination ? read_exact(file, (UINTN)size, destination) : EFI_OUT_OF_RESOURCES;
        file->Close(file);
        if (EFI_ERROR(status))
            return status;
    }
    if (!newc_member(&archive, "TRAILER!!!", 0, 0))
        return EFI_OUT_OF_RESOURCES;
    *used = archive.used;
    return EFI_SUCCESS;
}
