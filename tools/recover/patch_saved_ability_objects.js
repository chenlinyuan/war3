#!/usr/bin/env node
"use strict";

// Replace selected saved ability object IDs while preserving every other byte.
// This targets the serialized ability-object records used by the ALAS campaign
// save format. It is intended for stale equipment abilities left by old builds.

const fs = require("node:fs");
const path = require("node:path");
const zlib = require("node:zlib");
const { parse } = require("./w3z_probe");

const BLOCK_SIZE = 1 << 20;

function fail(message) {
    throw new Error(message);
}

function rawCode(value) {
    if (!/^[0-9A-Za-z]{4}$/.test(value || "")) {
        fail("raw code must be four ASCII characters: " + value);
    }
    return Buffer.from(value, "ascii");
}

function littleEndianCode(value) {
    return Buffer.from(rawCode(value)).reverse();
}

function findAll(buffer, needle) {
    const found = [];
    let offset = 0;
    while ((offset = buffer.indexOf(needle, offset)) >= 0) {
        found.push(offset);
        offset++;
    }
    return found;
}

function isSavedAbilityObject(raw, offset) {
    return (
        offset >= 8 &&
        offset + 6 <= raw.length &&
        raw.subarray(offset - 8, offset - 3).equals(
            Buffer.from([0, 0, 0, 0, 0]),
        ) &&
        raw[offset - 3] === 4 &&
        raw[offset - 1] === 0x0c &&
        raw[offset + 4] === 0 &&
        raw[offset + 5] === 0
    );
}

function abilityObjectOffsets(raw, code) {
    return findAll(raw, littleEndianCode(code)).filter((offset) =>
        isSavedAbilityObject(raw, offset)
    );
}

function blockStart(blocks, index) {
    let start = 0;
    for (let current = 0; current < index; current++) {
        start += blocks[current].uncompressedSize;
    }
    return start;
}

function blockForOffset(blocks, offset, length) {
    for (const block of blocks) {
        const start = blockStart(blocks, block.index);
        const end = start + block.uncompressedSize;
        if (offset >= start && offset + length <= end) {
            return block;
        }
    }
    fail(`no save block contains offset ${offset}`);
}

function compressBlock(data) {
    const compressed = zlib.deflateRawSync(data, {
        level: 1,
        finishFlush: zlib.constants.Z_SYNC_FLUSH,
    });
    return Buffer.concat([Buffer.from([0x78, 0x01]), compressed]);
}

function blockCRC(compressed, expandedSize) {
    const header = Buffer.alloc(12);
    header.writeUInt32LE(compressed.length, 0);
    header.writeUInt32LE(expandedSize, 4);
    const fold = (value) => ((value ^ (value >>> 16)) & 0xffff) >>> 0;
    return (
        fold(zlib.crc32(header)) |
        (fold(zlib.crc32(compressed)) << 16)
    ) >>> 0;
}

function rebuild(source, uncompressed, modifiedBlocks) {
    const parts = [
        Buffer.from(source.archive.subarray(0, source.header.headerSize)),
    ];
    for (const block of source.blocks) {
        const start = blockStart(source.blocks, block.index);
        const end = start + block.uncompressedSize;
        let compressed;
        if (modifiedBlocks.has(block.index)) {
            const data = uncompressed.subarray(start, end);
            compressed = compressBlock(data);
            const roundTrip = zlib.inflateRawSync(compressed.subarray(2), {
                finishFlush: zlib.constants.Z_SYNC_FLUSH,
            });
            if (!roundTrip.equals(data)) {
                fail(`block ${block.index} compression check failed`);
            }
        } else {
            const dataOffset = block.offset + 12;
            compressed = source.archive.subarray(
                dataOffset,
                dataOffset + block.compressedSize,
            );
        }
        const header = Buffer.alloc(12);
        header.writeUInt32LE(compressed.length, 0);
        header.writeUInt32LE(block.uncompressedSize, 4);
        header.writeUInt32LE(
            blockCRC(compressed, block.uncompressedSize),
            8,
        );
        parts.push(header, compressed);
    }
    const output = Buffer.concat(parts);
    output.writeUInt32LE(output.length, 0x20);
    output.writeUInt32LE(0, 0x40);
    output.writeUInt32LE(
        zlib.crc32(output.subarray(0, 0x44)) >>> 0,
        0x40,
    );
    return output;
}

function parseArguments(argv) {
    const [input, output, replacement, ...specs] = argv;
    if (!input || !output || !replacement || !specs.length) {
        fail(
            "usage: node patch_saved_ability_objects.js " +
            "INPUT.w3z OUTPUT.w3z REPLACEMENT CODE=COUNT...",
        );
    }
    if (path.resolve(input) === path.resolve(output)) {
        fail("output must differ from input");
    }
    const codes = specs.map((spec) => {
        const [code, countText, ...extra] = spec.split("=");
        rawCode(code);
        const count = Number(countText);
        if (
            extra.length ||
            !Number.isInteger(count) ||
            count < 1
        ) {
            fail("ability specification must be CODE=COUNT: " + spec);
        }
        return { code, count };
    });
    const seen = new Set();
    for (const item of codes) {
        if (seen.has(item.code)) {
            fail("duplicate ability code: " + item.code);
        }
        seen.add(item.code);
    }
    return { input, output, replacement, codes };
}

function main() {
    const args = parseArguments(process.argv.slice(2));
    rawCode(args.replacement);

    const source = parse(args.input);
    if (
        source.header.headerVersion !== 1 ||
        source.blocks[0].uncompressedSize !== BLOCK_SIZE ||
        source.trailerSize !== 0
    ) {
        fail("unsupported save header, first block, or trailer");
    }

    const raw = Buffer.from(source.uncompressed);
    const patched = Buffer.from(raw);
    const replacementBytes = littleEndianCode(args.replacement);
    const report = [];
    const changedOffsets = [];

    for (const item of args.codes) {
        const { code, count } = item;
        const offsets = abilityObjectOffsets(raw, code);
        if (offsets.length !== count) {
            fail(
                `expected ${count} saved ability objects for ${code}, ` +
                `found ${offsets.length}`,
            );
        }
        for (const offset of offsets) {
            replacementBytes.copy(patched, offset);
            changedOffsets.push(offset);
        }
        report.push({
            code,
            count: offsets.length,
            offsets,
        });
    }

    const modifiedBlocks = new Set(
        changedOffsets.map((offset) =>
            blockForOffset(source.blocks, offset, 4).index
        ),
    );
    const output = rebuild(source, patched, modifiedBlocks);
    fs.writeFileSync(args.output, output);

    const verification = parse(args.output);
    if (!verification.uncompressed.equals(patched)) {
        fail("written save does not inflate to the patched bytes");
    }
    for (const block of verification.blocks) {
        const dataOffset = block.offset + 12;
        const compressed = verification.archive.subarray(
            dataOffset,
            dataOffset + block.compressedSize,
        );
        if (block.checksum !== blockCRC(compressed, block.uncompressedSize)) {
            fail(`rebuilt block ${block.index} checksum is invalid`);
        }
    }
    for (const item of report) {
        if (abilityObjectOffsets(verification.uncompressed, item.code).length) {
            fail(`replacement did not remove every ${item.code} object`);
        }
    }
    if (
        !verification.archive.subarray(48, 64).equals(
            source.archive.subarray(48, 64),
        )
    ) {
        fail("save build or duration changed");
    }

    console.log(JSON.stringify({
        input: path.resolve(args.input),
        output: path.resolve(args.output),
        replacement: args.replacement,
        changedAbilities: changedOffsets.length,
        modifiedBlocks: [...modifiedBlocks].sort((a, b) => a - b),
        abilities: report,
        inputBytes: source.archive.length,
        outputBytes: output.length,
    }, null, 2));
}

try {
    main();
} catch (error) {
    console.error(error.stack || error);
    process.exit(1);
}
