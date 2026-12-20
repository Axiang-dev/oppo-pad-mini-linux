/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef OPD2515_RADIO_NEWC_H
#define OPD2515_RADIO_NEWC_H

struct newc_archive {
    UINT8 *data;
    UINTN capacity;
    UINTN used;
    UINT32 inode;
};

static UINT8 *newc_member(struct newc_archive *archive, const char *name,
                          UINT32 mode, UINT32 size)
{
    static const char digits[] = "0123456789abcdef";
    UINTN name_size = 1;
    while (name[name_size - 1])
        name_size++;

    if (archive->used > archive->capacity ||
        archive->capacity - archive->used < 110 + name_size + 3)
        return NULL;
    UINTN data_offset = (archive->used + 110 + name_size + 3) & ~(UINTN)3;
    if (archive->capacity - data_offset < (UINTN)size + 3)
        return NULL;
    UINTN end = (data_offset + size + 3) & ~(UINTN)3;
    UINT8 *header = archive->data + archive->used;
    for (UINTN i = archive->used; i < end; i++)
        archive->data[i] = 0;
    for (UINTN i = 0; i < 6; i++)
        header[i] = "070701"[i];
    UINT32 fields[] = {
        ++archive->inode, mode, 0, 0, 1, 0, size, 0, 0, 0, 0, (UINT32)name_size, 0
    };
    for (UINTN i = 0; i < sizeof(fields) / sizeof(fields[0]); i++)
        for (UINTN nibble = 0; nibble < 8; nibble++)
            header[6 + 8 * i + nibble] = digits[(fields[i] >> (28 - 4 * nibble)) & 15];
    for (UINTN i = 0; i < name_size; i++)
        header[110 + i] = name[i];
    archive->used = end;
    return archive->data + data_offset;
}

#endif
