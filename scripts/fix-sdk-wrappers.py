"""Use container-native loading for SDK compiler wrappers under Docker emulation."""
from pathlib import Path
sdk=Path('/build/openwrt-sdk-24.10.8-ath79-generic_gcc-13.3.0_musl.Linux-x86_64')
count=0
for folder in (sdk/'staging_dir').glob('toolchain-*'):
    for path in folder.rglob('*'):
        if path.is_symlink() or not path.is_file() or path.stat().st_size>2048:
            continue
        content=path.read_bytes()
        if b'export RUNAS_ARG0=' not in content:
            continue
        binary=path.parent/('.'+path.name+'.bin')
        if not binary.is_file():
            continue
        backup=path.with_name(path.name+'.portable-wrapper')
        if not backup.exists():
            backup.write_bytes(content)
        path.write_text('#!/usr/bin/env bash\nset -e\ndir="$(dirname "$0")"\nunset LD_PRELOAD RUNAS_ARG0\nexec -a "$0" "$dir/.'+path.name+'.bin" "$@"\n')
        count+=1
print('Adjusted',count,'compiler-tool wrappers')
