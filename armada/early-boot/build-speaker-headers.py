#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Derive OPD2515 speaker headers or runtime calibration from local ColorOS ACDB."""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from struct import iter_unpack, pack, unpack_from
import argparse
import tempfile


MODULES = {0x1700B911: "NXP RX", 0x1700B912: "NXP TX"}


def words(data, offset, count):
    return unpack_from(f"<{count}I", data, offset)


def chunks(data):
    if data[:4] != b"ACDB":
        raise ValueError("ACDB signature missing")
    offset = 12
    result = defaultdict(list)
    while offset < len(data):
        tag, size = unpack_from("<4sI", data, offset)
        begin = offset + 8
        offset = begin + size
        if offset > len(data):
            raise ValueError(f"Truncated chunk {tag!r}")
        result[tag].append(data[begin:offset])
    return result


def graph_modules(mapping):
    count, = words(mapping, 0, 1)
    head = 4
    for _ in range(count):
        subgraph, domains, size = words(mapping, head, 3)
        offset = head + 12
        head = offset + size
        for _ in range(domains):
            domain, modules = words(mapping, offset, 2)
            offset += 8
            for _ in range(modules):
                module, instance = words(mapping, offset, 2)
                yield subgraph, domain, module, instance
                offset += 8
        if offset != head:
            raise ValueError(f"Invalid graph extent for {subgraph:#x}")
    if head != len(mapping):
        raise ValueError("Unexpected trailing graph data")


def find_instances(mapping):
    return (entry for entry in graph_modules(mapping) if entry[2] in MODULES)


def calibration(sections, subgraph, instance):
    graph_table, = sections[b"CSLU"]
    key_table, = sections[b"CAKT"]
    lut, = sections[b"CDLU"]
    defs, = sections[b"CDDE"]
    offsets, = sections[b"CDDO"]
    pool, = sections[b"POOL"]

    offset = 4
    for _ in range(words(graph_table, 0, 1)[0]):
        graph, entries = words(graph_table, offset, 2)
        offset += 8
        if graph != subgraph:
            offset += entries * 8
            continue
        for _ in range(entries):
            key_off, lut_off = words(graph_table, offset, 2)
            offset += 8
            key_count, row_count = words(lut, lut_off, 2)
            if words(key_table, key_off, 1)[0] != key_count:
                raise ValueError("Calibration key count mismatch")
            keys = words(key_table, key_off + 4, key_count)
            for row_index in range(row_count):
                row_off = lut_off + 8 + row_index * (key_count + 3) * 4
                row = words(lut, row_off, key_count + 3)
                def_off, dot_off, _ = row[-3:]
                count, = words(defs, def_off, 1)
                if words(offsets, dot_off, 1)[0] != count:
                    raise ValueError("Calibration definition/offset count mismatch")
                for i in range(count):
                    iid, param = words(defs, def_off + 4 + i * 8, 2)
                    if iid != instance:
                        continue
                    pool_off, = words(offsets, dot_off + 4 + i * 4, 1)
                    size, = words(pool, pool_off, 1)
                    payload = pool[pool_off + 4:pool_off + 4 + size]
                    if len(payload) != size:
                        raise ValueError("Truncated calibration payload")
                    yield param, tuple(zip(keys, row[:key_count])), payload
        return


def graph_property_offsets(keys, values):
    offset = 4
    for _ in range(words(keys, 0, 1)[0]):
        key_count, entries = words(keys, offset, 2)
        offset += 8
        for _ in range(entries):
            lookup = words(keys, offset + key_count * 4, 1)[0]
            offset += (key_count + 1) * 4
            lookup_keys, rows = words(values, lookup, 2)
            if lookup_keys != key_count:
                raise ValueError("Mismatched graph key table width")
            for row in range(rows):
                yield words(values, lookup + 8 + row * (key_count + 2) * 4,
                            key_count + 2)[-1]
    if offset != len(keys):
        raise ValueError("Unexpected graph key table length")


def graph_properties(pool, table_offset, wanted):
    size, count = words(pool, table_offset, 2)
    cursor = table_offset + 8
    limit = table_offset + 4 + size
    for _ in range(count):
        graph, length = words(pool, cursor, 2)
        start = cursor + 8
        cursor = start + length
        if cursor > limit:
            raise ValueError("Invalid graph property extent")
        if graph not in wanted:
            continue
        driver_size, = words(pool, start, 1)
        spf_offset = start + 4 + driver_size
        spf_size, = words(pool, spf_offset, 1)
        position = spf_offset + 4
        if position + spf_size != cursor:
            raise ValueError("Mismatched SPF property size")
        while position < cursor:
            instance, param, length = words(pool, position, 3)
            position += 12
            end = position + length
            if end > cursor:
                raise ValueError("Truncated SPF property")
            yield graph, instance, param, pool[position:end]
            position += (length + 7) & ~7
        if position != cursor:
            raise ValueError("Unexpected SPF padding length")
    if cursor != limit:
        raise ValueError("Unexpected graph property table length")


def spf_parameter(instance, parameter, payload):
    return pack("<4I", instance, parameter, len(payload), 0) + payload + bytes(-len(payload) % 8)


def speaker_graph(sections, instances, capture=False, playback=False,
                  raw_tap=False, rx_tap=False, rx_input_tap=False,
                  playback_endpoint_s32=False, playback_mfc=False,
                  alsa_endpoint_sizes=False, sd1_input_tap=False, bypass_nxp_rx=False):
    rx_graph, tx_graph = 0xB0000002, 0xB00000D5
    wanted = {rx_graph, tx_graph}
    if {graph for graph, _, _, _ in instances} != wanted:
        raise ValueError("Unexpected NXP graph IDs")
    keys, = sections[b"GKVT"]
    values, = sections[b"GKVL"]
    pool, = sections[b"POOL"]
    mapping, = sections[b"SGIT"]
    module_ids = {iid for graph, _, _, iid in graph_modules(mapping) if graph in wanted}

    properties = defaultdict(set)
    for offset in set(graph_property_offsets(keys, values)):
        for graph, instance, param, payload in graph_properties(pool, offset, wanted):
            if instance != 1:
                raise ValueError("Graph-open property must target APM")
            properties[graph, param].add(payload)

    def stock_property(graph, param):
        payload, = properties[graph, param]
        return payload

    capture_iid = 0x4547
    capture_type = 0x07001001
    playback_iid = 0x6001
    raw_splitter = 0x6002
    mfc_iid = 0x6003
    if bypass_nxp_rx and (not playback or not raw_tap):
        raise ValueError("RX bypass is only available for the raw-feedback playback diagnostic")
    if sd1_input_tap and (not rx_tap or not playback_mfc or rx_input_tap or raw_splitter in module_ids):
        raise ValueError("SD1 input tap requires the 32-bit playback converter and RX capture")
    if playback_mfc and (not playback or not playback_endpoint_s32 or mfc_iid in module_ids):
        raise ValueError("Playback converter requires the 32-bit endpoint and a free instance ID")
    if rx_input_tap and (not rx_tap or raw_splitter in module_ids):
        raise ValueError("RX input tap requires an RX capture and a free splitter instance ID")
    if rx_tap and (not capture or not playback or raw_tap):
        raise ValueError("RX tap requires duplex playback and capture without the raw SD0 tap")
    if raw_tap and (not capture or raw_splitter in module_ids):
        raise ValueError("Raw tap requires capture and a free splitter instance ID")
    if playback and playback_iid in module_ids:
        raise ValueError("Playback endpoint instance ID is already in use")
    if capture and (0xB00000CE, 2, capture_type, capture_iid) not in set(graph_modules(mapping)):
        raise ValueError("Unexpected stock read endpoint")
    graph_open = bytearray()
    for param in (0x08001001, 0x08001000, 0x08001002, 0x08001003):
        fragments = [stock_property(graph, param) for graph in (rx_graph, tx_graph)]
        endpoints = ((0, rx_graph, 0x07001000, playback_iid, 0, 1, playback),
                     (0 if rx_tap else 1, rx_graph if rx_tap else tx_graph,
                      capture_type, capture_iid, 1, 0, capture),
                     (0, rx_graph, 0x07001011, raw_splitter, 1, 2, rx_input_tap),
                     (0, rx_graph, 0x07001015, mfc_iid, 1, 1, playback_mfc),
                     (0, rx_graph, 0x07001011, raw_splitter, 1, 2, sd1_input_tap),
                     (1, tx_graph, 0x07001011, raw_splitter, 1, 2, raw_tap))
        for index, expected_graph, module, iid, inputs, outputs, enabled in endpoints:
            if not enabled:
                continue
            fragment = fragments[index]
            if param == 0x08001002:
                groups, graph, container, count = words(fragment, 0, 4)
                if groups != 1 or graph != expected_graph or len(fragment) != 16 + count * 8:
                    raise ValueError("Unexpected stock container layout")
                fragments[index] = (pack("<4I", groups, graph, container, count + 1) +
                                    fragment[16:] + pack("<2I", module, iid))
            elif param == 0x08001003:
                count, = words(fragment, 0, 1)
                port_info = pack("<6I", iid, 1, 0x08001015, 8, inputs, outputs)
                fragments[index] = pack("<I", count + 1) + fragment[4:] + port_info
        count = sum(words(fragment, 0, 1)[0] for fragment in fragments)
        graph_open += spf_parameter(1, param, pack("<I", count) + b"".join(f[4:] for f in fragments))

    links = []
    for graph in (rx_graph, tx_graph):
        payload = stock_property(graph, 0x08001004)
        entries = list(iter_unpack("<4I", payload[4:]))
        if len(entries) != words(payload, 0, 1)[0]:
            raise ValueError("Mismatched stock link count")
        links.extend(link for link in entries if {link[0], link[2]} <= module_ids)
    if capture:
        # The stock splitter's second output is available for PCM capture.
        splitter = 0x418E if rx_tap else 0x4763
        if raw_tap:
            links.remove((0x4587, 1, 0x40EE, 2))
            links.extend(((0x4587, 1, raw_splitter, 2), (raw_splitter, 1, 0x40EE, 2)))
            splitter = raw_splitter
        if any(source == splitter and port == 3 for source, port, _, _ in links):
            raise ValueError("Selected splitter output is already connected")
        links.append((splitter, 3, capture_iid, 2))
    if playback:
        index = links.index((0x4012, 1, 0x40CC, 2))
        links[index] = (playback_iid, 1, 0x40CC, 2)
    if rx_input_tap:
        links.remove((playback_iid, 1, 0x40CC, 2))
        links.remove((0x418E, 3, capture_iid, 2))
        links.extend(((playback_iid, 1, raw_splitter, 2), (raw_splitter, 1, 0x40CC, 2),
                      (raw_splitter, 3, capture_iid, 2)))
    if bypass_nxp_rx:
        links.remove((playback_iid, 1, 0x40CC, 2))
        links.remove((0x40CC, 1, 0x418E, 2))
        links.append((playback_iid, 1, 0x418E, 2))
    if playback_mfc:
        links.remove((0x4007, 1, 0x4A3C, 2))
        links.extend(((0x4007, 1, mfc_iid, 2), (mfc_iid, 1, 0x4A3C, 2)))
    if sd1_input_tap:
        links.remove((mfc_iid, 1, 0x4A3C, 2))
        links.remove((0x418E, 3, capture_iid, 2))
        links.extend(((mfc_iid, 1, raw_splitter, 2), (raw_splitter, 1, 0x4A3C, 2),
                      (raw_splitter, 3, capture_iid, 2)))
    data = pack("<I", len(links)) + b"".join(pack("<4I", *link) for link in links)
    graph_open += spf_parameter(1, 0x08001004, data)

    # TX lists only the common protection link. RX repeats it alongside external links.
    control = stock_property(tx_graph, 0x08001061)
    if words(control, 0, 5) != (1, 0x4032, 0x80000000, 0x40CC, 0x80000000):
        raise ValueError("Unexpected NXP control link")
    graph_open += spf_parameter(1, 0x08001061, control)
    graph_close = spf_parameter(1, 0x08001005, pack("<3I", 2, rx_graph, tx_graph))
    feedback_graph = spf_parameter(1, 0x08001005, pack("<2I", 1, tx_graph))

    vi_config = bytearray()
    vi_records = sorted(set(calibration(sections, tx_graph, 0x40EE)))
    if [(pid, key, len(data)) for pid, key, data in vi_records] != [
            (0x10012D1A, (), 4), (0x10012D1B, (), 248)]:
        raise ValueError("Unexpected stock VI calibration")
    for param, _, payload in vi_records:
        vi_config += spf_parameter(0x40EE, param, payload)

    capture_records = sorted(set(calibration(sections, 0xB00000CE, capture_iid)))
    if [(param, key, len(data)) for param, key, data in capture_records] != [(0x08001007, (), 8)]:
        raise ValueError("Unexpected stock capture configuration")
    capture_config = b"".join(spf_parameter(capture_iid, param, data)
                              for param, _, data in capture_records)
    pcm = pack("<I6H2B2x", 48000, 16, 1, 16, 15, 1, 2, 1, 2)
    playback_config = spf_parameter(playback_iid, 0x0800100C,
                                    pack("<3I", 1, 0x09001000, len(pcm)) + pcm)

    endpoint_config = bytearray()
    # The secondary interface uses playback SD1 and feedback SD0 on this board.
    for graph, iid, sd_line in ((rx_graph, 0x4A3C, 2), (tx_graph, 0x4A62, 1)):
        interface = pack("<IIHH", 0, 1, sd_line, 1)
        if alsa_endpoint_sizes:
            interface += bytes(-len(interface) % 8)
        endpoint_config += spf_parameter(iid, 0x08001019, interface)
        entries = sorted(set(calibration(sections, graph, iid)))
        formats = {param: data for param, key, data in entries if not key and
                   param in (0x08001017, 0x08001018)}
        if formats.keys() != {0x08001017, 0x08001018}:
            raise ValueError("Missing stock I2S media or frame-size configuration")
        if playback_endpoint_s32 and graph == rx_graph:
            sample_rate, width, channels, data_format = unpack_from("<IHHI", formats[0x08001017])
            if (sample_rate, width, channels) != (48000, 24, 2):
                raise ValueError("Unexpected stock SD1 media format")
            formats[0x08001017] = pack("<IHHI", sample_rate, 32, channels, data_format)
        for param, data in sorted(formats.items()):
            if alsa_endpoint_sizes:
                data += bytes(-len(data) % 8)
            endpoint_config += spf_parameter(iid, param, data)
    if playback_mfc:
        endpoint_config += spf_parameter(mfc_iid, 0x08001024, pack("<I4H4x", 48000, 32, 2, 1, 2))

    nxp_config = bytearray()
    nxp_profile_zero = bytearray()
    for graph, _, _, instance in instances:
        by_param = defaultdict(dict)
        for param, key, data in calibration(sections, graph, instance):
            if key in by_param[param] and by_param[param][key] != data:
                raise ValueError("Ambiguous NXP calibration key")
            by_param[param][key] = data
        modes = {key for values in by_param.values() for key in values}
        for param, values in sorted(by_param.items()):
            variants = set(values.values())
            if set(values) == modes and len(variants) == 1:
                nxp_config += spf_parameter(instance, param, variants.pop())
            key = ((0xEF000000, 0),) if graph == rx_graph else ()
            nxp_profile_zero += spf_parameter(instance, param, values[key])

    return {
        "speaker_graph_open": graph_open,
        "speaker_graph_close": graph_close,
        "speaker_feedback_graph": feedback_graph,
        "speaker_vi_config": vi_config,
        "speaker_feedback_capture": capture_config,
        "speaker_playback_format": playback_config,
        "speaker_endpoint_config": endpoint_config,
        "speaker_nxp_config": nxp_config,
        "speaker_nxp_profile_zero": nxp_profile_zero,
    }


def write_header(output, graph):
    with output.open("w", encoding="ascii", newline="\n") as handle:
        handle.write("/* Generated from the verified OPD2515 stock ACDB. */\n")
        handle.write("#define SPEAKER_RX_TAP 0\n")
        for name, data in graph.items():
            handle.write(f"static const u8 {name}[] = {{\n")
            for offset in range(0, len(data), 12):
                handle.write("\t" + ", ".join(f"0x{b:02x}" for b in data[offset:offset + 12]) + ",\n")
            handle.write("};\n")


def write_runtime_calibration(output, graph):
    files = {
        "opd2515-vi.bin": graph["speaker_vi_config"],
        "opd2515-nxp-profile-zero.bin": graph["speaker_nxp_profile_zero"],
    }
    for name, data in files.items():
        (output / name).write_bytes(data)
        (output / name).chmod(0o600)
    (output / "SHA256SUMS").write_text(
        "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in files.items()),
        encoding="ascii",
        newline="\n",
    )


ACDB_SHA256 = "3762ee7b2ac4868f53be5817b67cb04cb455da8b46f7474bf4bf4c45365df156"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("acdb", type=Path)
    parser.add_argument("output", type=Path, help="New output directory")
    parser.add_argument("--runtime-calibration", action="store_true", help="Write the runtime calibration files")
    args = parser.parse_args()
    try:
        raw = args.acdb.read_bytes()
        if sha256(raw).hexdigest() != ACDB_SHA256:
            raise ValueError("Expected the verified OPD2515 ColorOS 16.0.10.500 ACDB")
        if args.output.exists() or args.output.is_symlink():
            raise ValueError("output must be a new directory")
        sections = chunks(raw)
        mapping, = sections[b"SGIT"]
        instances = list(find_instances(mapping))
        with tempfile.TemporaryDirectory(dir=args.output.parent, prefix=".speaker-") as work:
            output = Path(work) / "output"
            output.mkdir(mode=0o700)
            apm = speaker_graph(sections, instances)
            if args.runtime_calibration:
                write_runtime_calibration(output, apm)
            else:
                amdb = speaker_graph(sections, instances, capture=True, playback=True, raw_tap=True,
                                     playback_endpoint_s32=True, playback_mfc=True, alsa_endpoint_sizes=True)
                for name, graph, expected in (
                    ("apm", apm, "ab5bb0d50041e9eca87649755af5cb56a8a01602c04e2600928d660bebfbce94"),
                    ("amdb", amdb, "aa40e0ec1d8533e142064d21831a96a9b097df4870cf8c4a21b2bfc00021d6dc"),
                ):
                    path = output / f"{name}-stock-speaker-graph.h"
                    write_header(path, graph)
                    if sha256(path.read_bytes()).hexdigest() != expected:
                        raise ValueError(f"Speaker header differs from the verified build: {path.name}")
            output.rename(args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
