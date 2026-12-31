# Optional exact geometry packing
Official meshoptimizer 1.3.0 (MIT) source https://github.com/zeux/meshoptimizer; checked 9.8k stars, npm release SHA256 in evidence.
Use npm pack with --ignore-scripts and extract package in local node_modules after verification. No runtime network requests required after install.
Run: node compress-geometry.mjs SOURCE_JSON OUTPUT_JSON. Exact validation compares every position, normal, UV and index byte. Original geometry retained.
Real proof: 307,765 raw JSON bytes to 60,568 packed JSON bytes, 80.32% smaller, but ordinary gzip of source is only 20,954 bytes vs 38,060 packed+gzip. Do not universally replace gzip assets. Local direct files may benefit; test asset individually. Two exact 60-frame visual comparisons had SSIM 1.0 and identical decoded frame hashes. Same 540p/15 geometry capture times 12.6→9.3 sec and repeat 10.1→9.8 sec. Variability means no claim of guaranteed rendering speedup. No quality penalty in this exact sample.
