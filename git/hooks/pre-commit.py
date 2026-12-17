#!/usr/bin/env python3

import argparse
import fnmatch
import gzip
import hashlib
import os
import re
import subprocess
import sys

# Git runs this file as pre-commit and, through the links of those names,
# as commit-msg with the path of the commit message file and as pre-push
# with the name and URL of the remote.
hook_name = os.path.basename(sys.argv[0])
if hook_name not in ('commit-msg', 'pre-push'):
    hook_name = 'pre-commit'

print("Running {} security hook....".format(hook_name))

# Limits for rules
file_add_limit    = 20
file_change_limit = 50

# The following patterns are regular expressions and are matched
# case-insensitive.  They are matched anywhere with the string
# and can have leading or trailing characters and still match.

# Blocked paths (unless allowed below).
blocked_path_patterns = [
    r"flow/",
    r"\.gds",
    r"\.t?lef",
    r"\.def$",
    r"\.cdl",
    r"\.cal",
    r"\.v$",
    r"\.db",
    r"\.lib",
    r"\.t?gz",
    r"\.tar",
    r"tsmc",
    r"intel",
    r"rapidus",
    r"gf\d+",
    r"ca\d+",    # ARM cores
    r"\d+lp",    # Invecas
    r"sc\d+",    # ARM/Rapidus-style names
    r"sch\d+",   # ARM-style names
    r"cmos\d+",  # Rapidus-style names
    r"cln\d+",   # eg CLN65 (for ARM)
    r"scc9gena", # Sky90 library
    r"sky90",    # Sky90
    r"b15",      # Intel
    r"prtf_"     # PnR Tech File
]

# Allowed paths are exceptions to blocked paths above.
allowed_path_patterns = [
    r"^\.git/",
    r"^\.gitignore",
    r"^flow/\.gitignore",
    r"^flow/designs",
    r"^flow/docs",
    r"^flow/platforms/nangate45",
    r"^flow/platforms/sky130",
    r"^flow/platforms/asap7",
    r"^flow/platforms/gf180",
    r"^flow/platforms/ihp-sg13g2",
    r"^flow/platforms/ihp-sg13cmos5l",
    r"^flow/platforms/gt2n",
    r"^flow/platforms/common",
    r"^flow/scripts",
    r"^flow/settings.mk",
    r"^flow/test",
    r"^flow/tutorials",
    r"^flow/util",
    r"^flow/README.md$",
    r"^flow/Makefile$",
    r"^flow/\.bazelversion$",
    r"^flow/\.bazelrc$",
    r"^flow/MODULE\.bazel$",
    r"^flow/MODULE\.bazel\.lock$",
    r"^flow/WORKSPACE\.bazel$",
    r"^flow/BUILD$",
    r"^flow/BUILD\.bazel$",
    r"^((tools/OpenROAD/)?(src|openroad)/odb/)?src/[ld]ef(56)?/TEST",
    r"^((tools/OpenROAD/)?(src|openroad)/odb/)?test",
    r"^(tools/OpenROAD/)?(src|openroad)/ant/test",
    r"^(tools/OpenROAD/)?(src|openroad)/cgt/test",
    r"^(tools/OpenROAD/)?(src|openroad)/cts/test",
    r"^(tools/OpenROAD/)?(src|openroad)/cut/test",
    r"^(tools/OpenROAD/)?(src|openroad)/dbSta/test",
    r"^(tools/OpenROAD/)?(src|openroad)/dft/test",
    r"^(tools/OpenROAD/)?(src|openroad)/dpl/test",
    r"^(tools/OpenROAD/)?(src|openroad)/dpo/test",
    r"^(tools/OpenROAD/)?(src|openroad)/drt/test",
    r"^(tools/OpenROAD/)?(src|openroad)/est/test",
    r"^(tools/OpenROAD/)?(src|openroad)/exa/test",
    r"^(tools/OpenROAD/)?(src|openroad)/fin/test",
    r"^(tools/OpenROAD/)?(src|openroad)/fsv/test",
    r"^(tools/OpenROAD/)?(src|openroad)/gpl/test",
    r"^(tools/OpenROAD/)?(src|openroad)/gui/test",
    r"^(tools/OpenROAD/)?(src|openroad)/grt/test",
    r"^(tools/OpenROAD/)?(src|openroad)/ifp/test",
    r"^(tools/OpenROAD/)?(src|openroad)/mpl/test",
    r"^(tools/OpenROAD/)?(src|openroad)/pad/test",
    r"^(tools/OpenROAD/)?(src|openroad)/par/examples",
    r"^(tools/OpenROAD/)?(src|openroad)/par/test",
    r"^(tools/OpenROAD/)?(src|openroad)/pex/test",
    r"^(tools/OpenROAD/)?(src|openroad)/pdn/test",
    r"^(tools/OpenROAD/)?(src|openroad)/pdr/test",
    r"^(tools/OpenROAD/)?(src|openroad)/ppl/test",
    r"^(tools/OpenROAD/)?(src|openroad)/psm/test",
    r"^(tools/OpenROAD/)?(src|openroad)/psm/test",
    r"^(tools/OpenROAD/)?(src|openroad)/ram/test",
    r"^(tools/OpenROAD/)?(src|openroad)/rcx/test",
    r"^(tools/OpenROAD/)?(src|openroad)/ret/test",
    r"^(tools/OpenROAD/)?(src|openroad)/rmp/test",
    r"^(tools/OpenROAD/)?(src|openroad)/rsz/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?examples",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?dcalc/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?graph/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?liberty/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?network/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?parasitics/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?power/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?sdc/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?sdf/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?search/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?spice/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?util/test",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?verilog/test",
    r"^(tools/OpenROAD/)?(src|openroad)/stt/test",
    r"^(tools/OpenROAD/)?(src|openroad)/syn/src/flow",
    r"^(tools/OpenROAD/)?(src|openroad)/syn/test",
    r"^(tools/OpenROAD/)?(src|openroad)/tap/test",
    r"^(tools/OpenROAD/)?(src|openroad)/tst/test",
    r"^(tools/OpenROAD/)?(src|openroad)/upf/test",
    r"^(tools/OpenROAD/)?(src|openroad)/web/test",
    r"^(tools/OpenROAD/)?(src|openroad)/wmk/test",
    r"^(tools/OpenROAD/)?test",
    r"^(tools/OpenROAD/)?third-party/abc",
    r"^(tools/OpenROAD/)?third-party/slang-elab",
    r"^(tools/OpenROAD/)?third-party/sv-elab",
    r"^tools/yosys",
    
    # OpenSTA
    r"^examples",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?dcalc/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?graph/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?liberty/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?network/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?parasitics/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?power/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?sdc/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?sdf/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?search/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?spice/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?util/test",
    r"^(tools/OpenROAD/(src|openroad)/OpenSTA)?verilog/test",
]

# Files may not contain these patterns in their content anywhere (not
# just the changed portion).  All staged files are checked, even
# "allowed" files - there should still be no bad content in allowed
# files.  Commit messages and the names of pushed refs may not contain
# them either.
#
# Uses compiled expression for performance.
_base_content_patterns = r"""
       gf(?!(180|018))\d\d+ # Disallow gf12 but allow gf180
     | tsmc       # eg tsmc65lp
     | \d+lp      # eg 12LP (for Invecus)
     | \barm\b    # eg ARM
     | cln\d+     # eg CLN65 (for ARM)
     | sch\d+     # ARM-style
     | cypress    # eg Cypress Semiconductor
     | rapidus    # eg Rapidus
     | intel(?!l) # eg Intel (but not intelligent)
"""

_verific_content_pattern = r"""
       verific\b  # eg Verific (but not verification)
"""

block_content_patterns = re.compile(
    _base_content_patterns + "\n|" + _verific_content_pattern,
    re.VERBOSE | re.IGNORECASE)
block_non_verific_patterns = re.compile(
    _base_content_patterns,
    re.VERBOSE | re.IGNORECASE)

# Files to skip content checks on
skip_content_patterns = [
    r"\.gif$",
    r"\.jpg$",
    r"\.png$",
    r"\.webp$",
    r"\.pdf$",
    r"\.gif$",
    r"\.odt$",
    r"\.xlsx$",
    r"\.ipynb$",
    r"\.vcd$",
    r"\.a$",
    r"^(src|openroad)/sta/app/sta$",
    r"\.dat$",  # eg POWV9.dat
    r"\.gds(\.orig)?$",
    r"^README.md$",
    r"^flake.lock$",
    r"^(tools/OpenROAD/)?docs/index.(md|rst)$",
    r"^(tools/OpenROAD/)?docs/user/GettingStarted.(md|rst)$",
    r"^flow/README.md$",
    r"^flow/platforms/asap7/README.md$",
    r"^(tools/OpenROAD/)?bazel/openmp/kmp_i18n_default.inc",
    r"^(tools/OpenROAD/)?bazel/openmp/kmp_config.h",
    r"^(tools/OpenROAD/)?(src|openroad)/drt/src", # until cleaned up
    r"^(tools/OpenROAD/)?(src|openroad)/drt/cmake", # .../intel/vtune
    r"^(tools/OpenROAD/)?(src|openroad)/gpl/README.md$",
    r"^(tools/OpenROAD/)?(src|openroad)/gpl/test/large0[1-2].def(ok)?$",
    r"^(tools/OpenROAD/)?(src|openroad)/gpl/test/macro0[1-3].def(ok)?$",
    r"^(tools/OpenROAD/)?(src|openroad)/gpl/test/medium0[1-6].def(ok)?$",
    r"^(tools/OpenROAD/)?(src|openroad)/syn/src/CMakeLists.txt$",
    r"^(tools/OpenROAD/)?(src|openroad)/syn/src/verific/CMakeLists.txt$",
    r"^(tools/OpenROAD/)?(src|openroad)/syn/src/verific/driver.cc$",
    r"^(tools/OpenROAD/)?(src|openroad)/web/dist/index.min.html$",
    r"^(tools/OpenROAD/)?(src|openroad)/web/dist/index.html$",
    r"^(tools/OpenROAD/)?(src|openroad)/web/pnpm-lock.yaml$",
    r"^(tools/OpenROAD/)?(src|openroad)/web/test/pnpm-lock.yaml$",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?README.md$",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?examples/gcd_sky130hd.vcd.gz$",
    r"^(?:tools/OpenROAD/)?(?:(src|openroad)/sta/)?search/Sta.cc$",
    r"^(tools/OpenROAD/)?third-party/abc",
    r"^(tools/OpenROAD/)?third-party/slang-elab",
    r"^(tools/OpenROAD/)?MODULE.bazel",
    r"^(flow/platforms/)?sky130hd/chameleon",
    r"^(flow/designs/)?sky130hd/chameleon",
    r"^tools/yosys/",
    r"^tools/FakeRAM2.0/utils/verilog_exporter.py",
    r"^\.git/",
    r"^flow/designs/rapidus2hp/.*/test/test_params.py$",
    r"^flow/designs/rapidus2hp/utils/run_tests.sh$",
    r"^flow/designs/rapidus2hp/utils/.*.py$",
    r"^flow/designs/.*/metadata.*-ok.json$",
    r"^flow/designs/.*/config.mk$",
    r"^flow/designs/.*/config_mpl2.mk$",
    r"^flow/designs/.*/config_hier.mk$",
    r"^flow/designs/.*/config_synth.mk$",
    r"^flow/designs/.*/wrappers.tcl$",
    r"^flow/designs/.*/macros.v$",
    r"^flow/designs/src/.*\.sv2v\.v$",
    r"^flow/designs/.gitignore",
    r"^flow/designs/rapidus2hp/README.md$",
    r"^flow/designs/rapidus2hp/ibex/rapidus2hp_ibex_tune.yaml$",
    r"^flow/scripts/add_routing_blk.tcl$",
    r"^flow/scripts/floorplan.tcl$",
    r"^flow/test/core_tests.sh$",
    r"^flow/test/smoke.sh$",
    r"^flow/util/cell-veneer/wrap_stdcells.tcl",
    r"^flow/util/cell-veneer/lefdef.tcl",
    r"^flow/util/calBuffer.py",
    r"^flow/util/calPath.py",
    r"^flow/util/run.sh",
    r"^flow/Makefile$",
]

# Files to skip only the Verific content check on; other blocked content
# patterns (foundry/NDA keywords) are still enforced on these files.
skip_verific_patterns = [
    r"^\.dockerignore$",
    r"^\.gitignore$",
    r"^\.github/workflows/github-actions-yosys-verific-mock\.yml$",
    r"^build_openroad\.sh$",
    r"^docker/Dockerfile\.builder$",
    r"^docs/user/FlowVariables\.md$",
    r"^docs/user/OwnYosys\.md$",
    r"^etc/yosys/",
    r"^flow/designs/src/hello-vhdl/hello_vhdl\.vhd$",
    r"^flow/scripts/synth_preamble\.tcl$",
    r"^flow/scripts/variables\.yaml$",
    r"^(tools/OpenROAD/)?(src|openroad)/syn/BUILD$",
    r"^(tools/OpenROAD/)?(src|openroad)/syn/src/synthesis\.cpp$",
]

# For large files we keep an md5 hash of the contents to avoid the expense
# of scanning them with the block_content_patterns regex which is slow.
md5_whitelist = set((
    # OpenROAD
    'e68d7e44ebb11a713753cc3b4127fca8', # test/sky130hs/sky130_fd_sc_hs__tt_025C_1v80.lib
    '63f66e54f4d04b374e60756388e9c116', # test/sky130hs/sky130_fd_sc_hs__tt_025C_1v80.lib for pdn repair channel
    '7a1179ac0a93781ffdb07090ba8cf260', # test/sky130hd/sky130_fd_sc_hd__ff_n40C_1v95.lib
    'b29ffb80bf70e61b7064796c8702eb45', # src/rcx/test/generate_pattern.spefok
    '0f1a956ff22a003be485a678b3877fd5', # src/rcx/test/generate_pattern.defok (old)
    '4a36906520787cf238738a3cb6f46504', # src/rcx/test/generate_pattern.defok
    '303c92cc0ec313c0630d84f94313f6ac', # src/rcx/test/generate_pattern.vok (old)
    '119372cf939e41b7ddf24fb5758a750d', # src/rcx/test/generate_pattern.vok
    '35ddd551d88d1e491c939c6fc551e625', # src/par/examples/embedding-aware-partitioning/sparcT1_chip2.hgr
    'bc2394711bc7c8266d24e6bb43a0c061', # src/par/examples/timing-aware-partitioning/ariane.v

    '338775fa5ff59a87225454f9e3fb7d33', # src/pdn/test/soc_bsg_black_parrot_nangate45.defok
    '11c59e5f428eb51deee617620ed585bf', # src/pdn/test/soc_bsg_black_parrot_nangate45.pad_offset.defok
    '0ade01392aacde0bc812c1d00d8af487', # src/pdn/test/pads_black_parrot.defok (old)
    '21851e9df9ecc6764e3f9067d979dc1e', # src/pdn/test/pads_black_parrot.defok (new)
    'e60445d5a3dcb3efd2e003149a5e3347', # src/pdn/test/pads_black_parrot_flipchip.defok (old)
    '543f979cbf751130966023008ae832bd', # src/pdn/test/pads_black_parrot_flipchip.defok (new)
    'a080f178c55b63accb6f2c5245625221', # src/psm/test/sky130hd_data/zerosoc_pads.def
    'b31c5d6f621f1a227736e55591553393', # updated of above zerosoc_pads.def
    'ca302fddef1472111ca88b30d876f256', # another update of above zerosoc_pads.def

    # OpenROAD-flow-scripts
    '2d74c6a29a8cd18536ec332accfa76d1', # flow/platforms/sky130ram/sky130_sram_1rw1r_80x64_8/sky130_sram_1rw1r_80x64_8.lef
    '17d9ce812cf1b635c392750ac0ec69c3', # flow/platforms/sky130ram/sky130_sram_1rw1r_128x256_8/sky130_sram_1rw1r_128x256_8.lef
    '3d196f7e32be942538db4021fdd72927', # flow/platforms/sky130ram/sky130_sram_1rw1r_64x256_8/sky130_sram_1rw1r_64x256_8.lef
    '3f2e7428931bc5797727ddcd44ecb9c7', # flow/platforms/sky130hs/lib/sky130_fd_sc_hs__tt_100C_1v80.lib
    '3541e22e1ed76cddd2b104c8938b70e7', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SLVT_SS_nldm_201020.lib
    '6756222941e7d68d3c9cb90984c1bf83', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SLVT_TT_nldm_201020.lib
    'a3caea338431c290089ac110a9839f62', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SRAM_FF_nldm_201020.lib
    '557414126cb483fa25a66e3d17f76fe1', # flow/platforms/asap7/lib/asap7sc7p5t_OA_RVT_SS_nldm_201020.lib
    '421d20d1f12945d4979ae1c78da9aa2e', # flow/platforms/asap7/lib/asap7sc7p5t_AO_RVT_SS_nldm_201020.lib
    '35dc584334ba616972838ab7b4eadaea', # flow/platforms/asap7/lib/asap7sc7p5t_AO_LVT_TT_nldm_201020.lib
    '9e56e6d9790f1cd904914b41c6c0faad', # flow/platforms/asap7/lib/asap7sc7p5t_AO_RVT_FF_nldm_201020.lib
    'f514f36645928a32a7fbd1a232420831', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SRAM_SS_nldm_201020.lib
    '1d0a4b12b973072e2b8ac0c2d80d2a08', # flow/platforms/asap7/lib/asap7sc7p5t_OA_RVT_FF_nldm_201020.lib
    'cb552f32d836cee62e8fd8758ace59bc', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SRAM_TT_nldm_201020.lib
    'a8bb2a328dfaede8e653588dc9b1c062', # flow/platforms/asap7/lib/asap7sc7p5t_OA_LVT_TT_nldm_201020.lib
    'c801c520546a03e5fca703e6efaf4d44', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SLVT_FF_nldm_201020.lib
    'c0160f0735003cdda388782b7d3c2956', # flow/platforms/asap7/lib/asap7sc7p5t_AO_RVT_TT_nldm_201020.lib
    'a36d097e6c3d273f91c4ff4645ebd4a1', # flow/platforms/asap7/lib/asap7sc7p5t_AO_LVT_FF_nldm_201020.lib
    '353c6442fd0a631fe92dd1b4b53c7a57', # flow/platforms/asap7/lib/asap7sc7p5t_OA_LVT_FF_nldm_201020.lib
    '4aa64e2f86ac82f74fd7f85755e96de4', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SLVT_TT_nldm_201020.lib
    'b13ff982123b3ec7a3123e987a976266', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SLVT_SS_nldm_201020.lib
    'c5c12056efdf6971aca43fef7f7b93cd', # flow/platforms/asap7/lib/asap7sc7p5t_OA_RVT_TT_nldm_201020.lib
    '73ce20b16bdd41403b3785e592dbee13', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SRAM_FF_nldm_201020.lib
    'f5b5ea21025ddec37e157b563f7f4db8', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SRAM_TT_nldm_201020.lib
    'd3cbcdde427e44edc87e7c750303b6ad', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SRAM_SS_nldm_201020.lib
    'dda503333c1948a41fd17296b8839a09', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SLVT_FF_nldm_201020.lib
    'cdd685451262808f8f77bd8040c8b230', # flow/platforms/asap7/lib/asap7sc7p5t_OA_LVT_SS_nldm_201020.lib
    '6d1b8586754b2cdcde73695662c2ab65', # flow/platforms/asap7/lib/asap7sc7p5t_AO_LVT_SS_nldm_201020.lib
    '87827d7810febeb69a0a19e9af520642', # flow/designs/sky130hd/microwatt/gds/Microwatt_FP_DFFRFile.gds.gz
    '287e146444ded121d259f82dfe8f3a28', # flow/designs/sky130hd/microwatt/gds/RAM512.gds.gz
    'cb1e9c44a755ceebeb846f33c658a0c8', # flow/designs/nangate45/mempool_tile/mempool_tile_wrap.v

    'eeb17d41504b1c00c7f2dcb9068394e9', # flow/platforms/asap7/lib/asap7sc7p5t_AO_LVT_FF_nldm_211120.lib
    'e0bf755d44fbf5bd0ab56e38eff99d30', # flow/platforms/asap7/lib/asap7sc7p5t_AO_LVT_SS_nldm_211120.lib
    '3d34a74024fb048977a2a64d3b877ed4', # flow/platforms/asap7/lib/asap7sc7p5t_AO_LVT_TT_nldm_211120.lib
    '4ab7811f2c051cf52e7acaab6b8f2271', # flow/platforms/asap7/lib/asap7sc7p5t_AO_RVT_FF_nldm_211120.lib
    '40f0f11eb1cf9ed719d7a35bf02f45ed', # flow/platforms/asap7/lib/asap7sc7p5t_AO_RVT_SS_nldm_211120.lib
    '018cca52aa26dd6b5988f602f79573cc', # flow/platforms/asap7/lib/asap7sc7p5t_AO_RVT_TT_nldm_211120.lib
    '4686350746e96c87832a212ccc0e11d1', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SLVT_FF_nldm_211120.lib
    'f8567ed75247fdd4b2045b551f117002', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SLVT_SS_nldm_211120.lib
    'c0eb655da9d8b9065cef83fd2f9e4c41', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SLVT_TT_nldm_211120.lib
    'd2561b1cd20a0d3908ad09c3e21faaa4', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SRAM_FF_nldm_211120.lib
    'c193a820781df58232d955b497d7ea21', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SRAM_SS_nldm_211120.lib
    '86647167cc8baa250b859960f9b533b3', # flow/platforms/asap7/lib/asap7sc7p5t_AO_SRAM_TT_nldm_211120.lib
    'afeae05e16e8dfa6e38908e09d6c8bef', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_LVT_FF_nldm_220122.lib
    'fca677b7a1902ce9b2ab76fe2d86e442', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_LVT_SS_nldm_220122.lib
    'c170651f484eded37af7b010ec201a3d', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_LVT_TT_nldm_220122.lib
    '584031b7f4a68c85843d3da44c67949f', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_RVT_FF_nldm_220122.lib
    'f750a5468f6821139ba137476a208dd7', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_RVT_SS_nldm_220122.lib
    'a6f01b9e832baa8758dde53d9a2fbc93', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_RVT_TT_nldm_220122.lib
    'dff6309638afa2d887d2943e87dd4b4e', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_SLVT_FF_nldm_220122.lib
    '0f3da098783edbb401f5a947d4442432', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_SLVT_SS_nldm_220122.lib
    '5048e252e88012afe9075684e6325f5b', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_SLVT_TT_nldm_220122.lib
    'dd5645097f05929e9a4ffd0ec200dbed', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_SRAM_FF_nldm_220122.lib
    'a95b60c08d73ffd59b6ee71bf6ca969c', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_SRAM_SS_nldm_220122.lib
    'e74f7e5a661aca152f1f8c3a19270e69', # flow/platforms/asap7/lib/asap7sc7p5t_INVBUF_SRAM_TT_nldm_220122.lib
    'cc6c960e268ab3c616409b217d6b0011', # flow/platforms/asap7/lib/asap7sc7p5t_OA_LVT_FF_nldm_211120.lib
    'c53933ff50d6e7bef5b08f339f19d6fa', # flow/platforms/asap7/lib/asap7sc7p5t_OA_LVT_SS_nldm_211120.lib
    '8203bc5cdbda524b76bd28d35e630826', # flow/platforms/asap7/lib/asap7sc7p5t_OA_LVT_TT_nldm_211120.lib
    'c4125f8e2f04e5941d92ab87d5567563', # flow/platforms/asap7/lib/asap7sc7p5t_OA_RVT_FF_nldm_211120.lib
    '273f4ab932786264178704c121a9f3ea', # flow/platforms/asap7/lib/asap7sc7p5t_OA_RVT_SS_nldm_211120.lib
    'ef8ca7b8be646b5b15ccdff776dcfa6d', # flow/platforms/asap7/lib/asap7sc7p5t_OA_RVT_TT_nldm_211120.lib
    '411acd5b95f75cfc1405925ebd11780f', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SLVT_FF_nldm_211120.lib
    'e3807f5e91fcb915fe231d0ce60874cc', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SLVT_SS_nldm_211120.lib
    '698f21638c2040243bce6e57a0afd5ac', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SLVT_TT_nldm_211120.lib
    '71b17cbd42abf6d0d637da126e07772a', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SRAM_FF_nldm_211120.lib
    'ea7a2cd04f43ba04cb366207493b9d09', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SRAM_SS_nldm_211120.lib
    '97d9a921b9af593667db471d6b7bb885', # flow/platforms/asap7/lib/asap7sc7p5t_OA_SRAM_TT_nldm_211120.lib
    '2b6ecf78280b0041b6043f36ae48a459', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_LVT_FF_nldm_220123.lib
    'e94798d2fdbaa028d23cc2f6b5ef34d3', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_LVT_SS_nldm_220123.lib
    '6c736d8c2f831822c45f38724b4ecb11', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_LVT_TT_nldm_220123.lib
    '9ffdf5ebb0392aebaa1c976f8b3101d4', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_RVT_FF_nldm_220123.lib
    '6866ea78346b3ac2a630bbd752a9c50f', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_RVT_SS_nldm_220123.lib
    'b5e4b8552ecb6d07926b0d55a5c6361b', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_RVT_TT_nldm_220123.lib
    'abfc07f4072a571e8835605a9cb5125d', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_SLVT_FF_nldm_220123.lib
    '3d7ec4e7bcc3e4d34609aea76239a9d7', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_SLVT_SS_nldm_220123.lib
    'cc4456a1a6af57c879cab6855aa4a733', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_SLVT_TT_nldm_220123.lib
    'b1c83951043025a8764367e723083cda', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_SRAM_FF_nldm_220123.lib
    '78d7269168f7a8510820267c4821b886', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_SRAM_SS_nldm_220123.lib
    '108a8fab6d1b1a378017bb19efa7c5bb', # flow/platforms/asap7/lib/asap7sc7p5t_SEQ_SRAM_TT_nldm_220123.lib
    '83993851d568ab1d10a81ac7d99aac52', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_LVT_FF_nldm_211120.lib
    '5a023c4b5c68ee8ffa83818d4903e0f5', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_LVT_SS_nldm_211120.lib
    '9c38e88ab287c2004e9eb2875b3b88bf', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_LVT_TT_nldm_211120.lib
    '435aaa1153ef048e05ba455a8fc4e977', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_RVT_FF_nldm_211120.lib
    'f295c7c36e208ae52f8f5d8e17005ca5', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_RVT_SS_nldm_211120.lib
    '1a2d30afdfb8813fb887cc9a7e8853ce', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_RVT_TT_nldm_211120.lib
    '5737757cde74a0f83b640b461fb5a21a', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_SLVT_FF_nldm_211120.lib
    '7ddafeac4c032a4fb5dcd75566925e2a', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_SLVT_SS_nldm_211120.lib
    '1e4b05df7fefb87a8512df34722d592d', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_SLVT_TT_nldm_211120.lib
    'a45990f40a27ffb1a7cc18b49245381c', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_SRAM_FF_nldm_211120.lib
    'ca2737548b647d564cd49491d5405253', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_SRAM_SS_nldm_211120.lib
    '23c466ad629644d475ad9aea70c9d140', # flow/platforms/asap7/lib/asap7sc7p5t_SIMPLE_SRAM_TT_nldm_211120.lib
    '7f8441e44c293e86ba66bd955e5fefec', # flow/platforms/asap7/lib/CCS/asap7sc7p5t_AO_RVT_FF_ccs_211120.lib.gz
    '018308643b530d5f132e306d59912188', # flow/platforms/asap7/lib/CCS/asap7sc7p5t_OA_RVT_FF_ccs_211120.lib.gz

    # OpenSTA
    '3fa1a5d94780850c447328ef58818426', # examples/gcd_sky130hd.saif.gz
    'ca325c1b3482d140c1409cfb272b40a7', # examples/gcd_sky130hd.vcd.gz
    '8fedead39f8766a68a63a98440142acb', # examples/nangate45_fast.lib.gz
    '3b9185eaab013165d0f5a89f7d9d1a2e', # examples/nangate45_slow.lib.gz
    'c94625809f3bfffb31d95e58111f859c', # examples/nangate45_typ.lib.gz
    '1d4440cf42648d62aea5ef6ebbd58aca', # examples/sky130hd_tt.lib.gz
    'b26c167162182b8d547688d14defa593', # test/asap7_ccsn.lib.gz
    '8c820a36d21636ae40525762d2db2ae1', # test/asap7_invbuf.lib.gz
    'edbe2ddcdeb34b419803621f26647ef3', # test/asap7_seq.lib.gz
    '2b348a7b70ad3fef5afe6502359cfe78', # test/asap7_simple.lib.gz
    'eb6adcd27132d75e4d27b0c25236d2ef', # test/asap7_small.lib.gz
    '2ff6395a7d53f7f5e83611150f7754ef', # test/gf180mcu_sram.lib.gz

))

md5_whitelist_cutoff = 15 * 1024 * 1024 # 15 Mb

# Commits to these repos aren't checked as they are
# never to be made public and are intended for confidential
# data.
repos_secure = set((
    '(.*or-[0-9]:)?/platforms/gf12.git',
    '(.*or-[0-9]:)?/platforms/gf55.git',
    '(.*or-[0-9]:)?/platforms/tsmc65lp.git',
    '(.*or-[0-9]:)?/platforms/intel22.git',
    '(.*or-[0-9]:)?/platforms/intel16.git',
    '(.*dfm:)?/home/zf4_projects/OpenROAD-guest/platforms/gf12.git',
    '(.*dfm:)?/home/zf4_projects/OpenROAD-guest/platforms/gf55.git',
    '(.*dfm:)?/home/zf4_projects/OpenROAD-guest/platforms/tsmc65lp.git',
    '(.*dfm:)?/home/zf4_projects/OpenROAD-guest/platforms/intel22.git',
    '(.*dfm:)?/home/zf4_projects/OpenROAD-guest/platforms/intel16.git',
))

# When merging a commit that is already on the trusted branch of one of
# these remotes, files carried in unchanged from that commit are not
# counted against the file limits; that branch's content was reviewed
# and checked when first committed.  The private OpenROAD and
# OpenROAD-flow-scripts repos are included because their master
# mirrors public master.  Each pattern must match the whole remote URL
# (ignoring case, as GitHub does);
# private PDK repos must never be listed here.
#
# Trust rests on the local remote URLs and remote-tracking refs, which
# the user controls.  This guards against accidents, not a user set on
# bypassing the limits (who can also use --no-verify); enforcing the
# limits against that needs a server-side check.
_github = r'(git@github\.com:|ssh://git@github\.com/|https://github\.com/)'
trusted_merge_remotes = (
    _github + r'The-OpenROAD-Project/OpenROAD(-flow-scripts)?(\.git)?/?',
    _github + r'The-OpenROAD-Project-private/OpenROAD(-flow-scripts)?(\.git)?/?',
)
trusted_merge_branch = 'master'

def error(msg):
    msg = '\n\nERROR: {}\n\nTo request an exception please file an issue on GitHub' \
      .format(msg)
    sys.exit(msg)


def run_command(command):
    '''Runs command and returns its output lines.  A list is run without a
    shell; use one whenever an argument comes from a file name, remote
    name or other outside data.'''
    r = subprocess.run(command,
                       stdout=subprocess.PIPE,
                       encoding='latin-1',
                       shell=isinstance(command, str))
    r.check_returncode()

    # Split the output into lines
    return r.stdout.rstrip().split('\n')


def check_content(name, args, whole_file=False):
    for pattern in skip_content_patterns:
        if re.search(pattern, name, re.IGNORECASE):
            if args.verbose:
                print("Skipping content check on {}".format(name))
            return

    # Submodules updates will show up as names to be checked but they
    # should have their contents checked when the submodule itself
    # was committed to. Skip them here.
    if os.path.isdir(name):
        print("Skipping content check on subdir {}".format(name))
        return

    if whole_file or name.endswith('.gz'):
        if os.path.islink(name):
            if args.verbose:
                print("Skipping link", name)
            return

        # Check big files in the md5 whitelist
        size = os.stat(name).st_size
        if size >= md5_whitelist_cutoff:
            with open(name, 'rb') as f:
                contents = f.read()
            md5_hash = hashlib.md5(contents).hexdigest()
            if md5_hash in md5_whitelist:
                if args.verbose:
                    print('Skipping big {} with hash {}',  name, md5_hash)
                return
            else:
                error('File {} is big but not whitelisted (hash {})'.format(name, md5_hash))

        if name.endswith('.gz'):
            with gzip.open(name, mode='rt', encoding='utf-8', errors='replace') as f:
                lines = f.readlines()
        else:
            with open(name, encoding='utf-8', errors='replace') as f:
                lines = f.readlines()
    else:
        # the : in front of the file name gets the staged version of the
        # file, not what is currently on disk unstaged which could be
        # different (and possibly not contain the keyword).  We check the
        # whole file not just the changed portion.
        lines = run_command(['git', 'show', ':' + name])
    skip_verific = any(
        re.search(pattern, name, re.IGNORECASE)
        for pattern in skip_verific_patterns
    )
    if skip_verific and args.verbose:
        print("Skipping verific content check on {}".format(name))
    patterns = (block_non_verific_patterns if skip_verific
                else block_content_patterns)
    for cnt, line in enumerate(lines):
        # re.search matches anywhere in the line
        if re.search(patterns, line):
            msg = "File {} contains blocked content" \
                " on line {} :\n  {}" \
                .format(name,
                        cnt + 1,
                        line)
            error(msg)


def is_blocked(name, args):
    'Is this name blocked by the path patterns?'
    blocked = False
    for pattern in blocked_path_patterns:
        if re.search(pattern, name, re.IGNORECASE):
            blocked = True
            if args.verbose:
                print("{} matches blocked {}".format(name, pattern))
            break
    if blocked:
        for pattern in allowed_path_patterns:
            if re.search(pattern, name, re.IGNORECASE):
                blocked = False
                if args.verbose:
                    print("{} matches allowed {}".format(name, pattern))
                break
    return blocked


def parse_args(args):
    parser = argparse.ArgumentParser(description='Commit checker')
    parser.add_argument('--local', action='store_true')
    parser.add_argument('--messages', metavar='REVISION_RANGE',
                        help='check the messages of these commits, '
                        'e.g. origin/master..HEAD')
    parser.add_argument('--text', metavar='FILE',
                        help='check only the text in FILE (- for standard '
                        'input), e.g. a pull request title or description')
    parser.add_argument('--report', action='store_true')
    parser.add_argument('--verbose', action='store_true')
    return parser.parse_args(args)


def merge_heads():
    'Returns the commits being merged, or [] when not merging.'
    path = run_command(['git', 'rev-parse', '--git-path', 'MERGE_HEAD'])[0]
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return f.read().split()  # an octopus merge lists several


def is_commit(revision):
    'Does revision name a commit that is in this repo?'
    r = subprocess.run(['git', 'rev-parse', '--verify', '--quiet',
                        '--end-of-options', revision + '^{commit}'],
                       stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    return r.returncode == 0


def trusted_refs():
    '''Returns the remote-tracking ref of trusted_merge_branch for each
    remote that matches trusted_merge_remotes and has that branch.'''
    refs = []
    for remote in run_command(['git', 'remote']):
        if not remote:
            continue
        url = run_command(['git', 'remote', 'get-url', remote])[0]
        if not any(re.fullmatch(p, url, re.IGNORECASE)
                   for p in trusted_merge_remotes):
            continue
        ref = 'refs/remotes/{}/{}'.format(remote, trusted_merge_branch)
        if is_commit(ref):
            refs.append(ref)
    return refs


def is_trusted_commit(commit, args):
    'Is commit on one of the trusted_refs?'
    for ref in trusted_refs():
        r = subprocess.run(['git', 'merge-base', '--is-ancestor', '--', commit, ref],
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        if r.returncode == 0:
            if args.verbose:
                print('Merge head {} is on trusted {}'.format(commit, ref))
            return True
    return False


def new_in_merge(names, args):
    '''Returns the subset of names whose staged content differs from every
    trusted merge head.  Outside a merge, returns names unchanged.'''
    counted = set(names)
    for head in merge_heads():
        if is_trusted_commit(head, args):
            differs = run_command(['git', 'diff', '--cached', '--name-only', head])
            counted &= set(differs)
        elif args.verbose:
            print('Merge head {} is not on a trusted remote; counting all of its files'
                  .format(head))
    return counted


def walk_error(e):
    raise e


def local(top, args):
    """Check the local tree not the git diff.  This is for private to
    public prechecking.  Submodule contents are checked in their own repos.
    """
    index = subprocess.run(['git', 'ls-files', '--stage', '-z'],
                           stdout=subprocess.PIPE, check=True).stdout
    submodules = set()
    for entry in index.split(b'\0'):
        if entry:
            metadata, path = entry.split(b'\t', 1)
            if metadata.split()[0] == b'160000':
                submodules.add(os.fsdecode(path))

    for root, dirs, files in os.walk(top,
                                     onerror=walk_error):
        dirs[:] = [name for name in dirs
                   if os.path.relpath(os.path.join(root, name), top)
                   not in submodules]
        assert(root.startswith(top))
        if root == top:
            root = ''
        else:
            root = root[len(top)+1:]
        for name in files:
            full_name = os.path.join(root, name)
            if is_blocked(full_name, args):
                msg = "File name is blocked: {}".format(full_name)
                error(msg)
            check_content(full_name, args, whole_file=True)


def check_remotes_secure():
    repos = run_command('git remote --verbose')
    # Example line:
    # origin    /home/zf4_projects/OpenROAD-guest/platforms/gf12.git (fetch)
    for line in repos:
        if not line: # local repo (used for testing)
            return False
        (name, url, _) = re.split('\t| \\(', line)
        found = False
        for repo_pattern in repos_secure:
            if re.match(repo_pattern, url):
                found = True
                break
        if not found:
            return False
    return True

def git_config(key, default):
    'Returns the value of the git config key, or default when it is unset.'
    r = subprocess.run(['git', 'config', '--get', key],
                       stdout=subprocess.PIPE,
                       encoding='utf-8', errors='replace')
    return r.stdout.rstrip('\n') if r.returncode == 0 else default


def comment_prefix():
    '''Returns the prefix of comment lines in an edited commit message, or
    None when git picks one for each message ("auto").  To git,
    core.commentChar and core.commentString are one setting and the last
    one set wins.'''
    r = subprocess.run(['git', 'config', '-z', '--get-regexp',
                        r'^core\.comment(char|string)$'],
                       stdout=subprocess.PIPE,
                       encoding='utf-8', errors='replace')
    # Each setting is "<key>\n<value>\0", in the order git reads them.
    settings = [s for s in r.stdout.split('\0') if s]
    if r.returncode != 0 or not settings:
        return '#'
    value = settings[-1].partition('\n')[2]
    return None if value.lower() == 'auto' else value


# What follows the comment prefix on the line where git cuts off an
# edited message (the diff shown by git commit --verbose comes after it).
scissors = ' ------------------------ >8 ------------------------'


def message_problems(text, edited=False, cleanup='default', comment='#',
                     name='Commit message'):
    '''Returns a description of each line of commit message text that
    has blocked content.  A message that went through the editor is
    checked as git records it: without what git cuts off at the scissors
    line and, when the cleanup mode strips them, without comment lines.
    Otherwise every line is checked, since git records comment lines of
    a message given by -m or -F.

    The commit-msg hook cannot see the --cleanup and --verbose options
    of git commit, so this follows the config; the pre-push hook checks
    the messages that were recorded.'''
    lines = text.split('\n')
    end = len(lines)
    if edited and comment + scissors in lines:
        cut = lines.index(comment + scissors)
        if cleanup == 'scissors':
            end = cut
        else:
            # Git cuts here only for commit --verbose.  Take a diff that
            # follows the line, after comment lines only, as the sign of
            # it; otherwise git records the lines below as written.
            for i in range(cut + 1, len(lines)):
                if lines[i].startswith('diff --git '):
                    end = i
                    break
                if not lines[i].startswith(comment):
                    break

    strip_comments = edited and cleanup in ('default', 'strip')
    problems = []
    for cnt, line in enumerate(lines[:end]):
        if strip_comments and line.startswith(comment):
            continue
        if re.search(block_content_patterns, line):
            problems.append("{} contains blocked content"
                            " on line {} :\n  {}"
                            .format(name,
                                    cnt + 1,
                                    line))
    return problems


def fail_on(problems):
    'Reports all of the problems as one error, if there are any.'
    if problems:
        error('\n\n'.join(problems))


def check_message(text, edited, cleanup='default', comment='#',
                  name='Commit message'):
    'Fails if the commit message text has any of the message_problems.'
    fail_on(message_problems(text, edited, cleanup, comment, name))


def commit_message_problems(revisions, what):
    '''Returns the message_problems of each commit that git log lists
    for the revisions arguments; what describes them in an error.'''
    r = subprocess.run(['git', 'log', '--no-show-signature',
                        '--encoding=UTF-8', '--format=%H%n%B%x00'] + revisions,
                       stdout=subprocess.PIPE,
                       encoding='utf-8', errors='replace')
    if r.returncode != 0:
        sys.exit('\n\nERROR: cannot list {}'.format(what))

    problems = []
    for record in r.stdout.split('\0'):
        commit, _, message = record.lstrip('\n').partition('\n')
        if commit:
            problems += message_problems(
                message, name='Message of commit {}'.format(commit[:12]))
    return problems


def check_messages(revision_range):
    '''Checks the message of each commit in revision_range.  This is for
    checking the commits a push would publish, which may not have been
    made with the commit-msg hook installed.'''
    fail_on(commit_message_problems(['--end-of-options', revision_range],
                                    'the commits of ' + revision_range))


def commit_msg(path):
    'The commit-msg hook.  Checks the commit message in the file at path.'
    if check_remotes_secure():
        print('All git remotes are secure, checking skipped')
        return

    with open(path, encoding='utf-8', errors='replace') as f:
        text = f.read()

    comment = comment_prefix()
    # Git sets GIT_EDITOR=: for the hook when no editor is run.  The
    # prefix git picks for "auto" is unknown here, so check every line.
    edited = os.environ.get('GIT_EDITOR') != ':' and comment is not None
    check_message(text, edited, git_config('commit.cleanup', 'default'),
                  comment or '#')

    print("Passed")


def pre_push(remote, url):
    '''The pre-push hook.  Checks the name of each ref pushed to the
    remote at url and the messages of the commits the push publishes:
    those that are on neither a remote-tracking ref of the remote nor one
    of the trusted_refs.  This reads the messages as recorded, and covers
    commits that never ran the commit-msg hook (cherry-pick, rebase,
    --no-verify).'''
    if any(re.match(pattern, url) for pattern in repos_secure):
        print('Pushing to a secure remote, checking skipped')
        return

    published = ['--remotes=' + remote] + trusted_refs()
    problems = []
    # Git gives a line for each ref on stdin:
    # <local ref> <local object> <remote ref> <remote object>
    for line in sys.stdin:
        _, local, remote_ref, remote_object = line.split()
        if set(local) == {'0'}:  # deletes the remote ref
            continue
        if re.search(block_content_patterns, remote_ref):
            problems.append("Name of pushed ref contains blocked content :\n  {}"
                            .format(remote_ref))
        revisions = [local, '--not'] + published
        if is_commit(remote_object):  # absent for a new ref or when not fetched
            revisions.append(remote_object)
        problems += commit_message_problems(
            revisions, 'the commits pushed to {}'.format(remote_ref))
    fail_on(problems)

    print("Passed")


def is_golden_file(name):
    '''True for a test golden file such as foo.ok or foo.defok.'''
    return fnmatch.fnmatch(os.path.basename(name), '*.*ok')


def main(args):
    # subprocess.run doesn't exist before 3.5
    if sys.version_info < (3, 5):
        sys.exit("Python 3.5 or later is required")

    if args.text:
        if args.text == '-':
            text = sys.stdin.buffer.read().decode('utf-8', errors='replace')
            name = 'Text on standard input'
        else:
            with open(args.text, encoding='utf-8', errors='replace') as f:
                text = f.read()
            name = 'Text in {}'.format(args.text)
        check_message(text, edited=False, name=name)
        print("Passed")
        return

    # Make sure this is running from the top level of the repo
    try:
        top = run_command('git rev-parse --show-toplevel')[0]
    except:
        error('Not running in git repo: {}'.format(os.getcwd()))

    # Make sure we are running from the root (always true as a hook
    # but not if run manually)
    if os.getcwd() != top:
        print('Running from {}'.format(top))
        os.chdir(top)

    if args.messages:
        check_messages(args.messages)
    if args.local:
        local(top, args)
    if args.messages or args.local:
        print("Passed")
        return

    if check_remotes_secure():
        print('All git remotes are secure, checking skipped')
        return

    # Get status of the staged files
    lines = run_command('git diff --cached --name-status')
    if len(lines[0]) == 0:
        # print instead of exit to allow git commit --amend
        print('Nothing staged, nothing to scan')
        return

    # Split the lines in status & file.  Fields are tab-separated, so
    # filenames may contain spaces.
    lines = [l.split('\t') for l in lines]
    for l in lines:
        if l[0].startswith('R'): # Handle renames
            assert(len(l) == 3)
            l[0] = 'R'  # Strip off score
            del l[1]    # remove old name
        assert(len(l) == 2)     # sanity check : <status> <file>
        assert(len(l[0]) == 1)  # sanity check : <status> is one char

    # In a merge, files taken unchanged from a trusted merge head are not
    # counted against the limits.  Every staged file still gets the path
    # and content checks below.
    counted = new_in_merge([f[1] for f in lines], args)
    if args.report and len(counted) < len(lines):
        print("Not counted (unchanged from a trusted merge head): {}"
              .format(len(lines) - len(counted)))

    # Newly added files
    added = [f[1] for f in lines if f[0] == 'A' and f[1] in counted]
    num_added = len(added)

    # Deleted files
    deleted = [f[1] for f in lines if f[0] == 'D']
    num_deleted = len(deleted)

    # This is all other changes, including modify, rename, copy.  Test
    # golden files (*.*ok, e.g. foo.ok, foo.defok) are not counted: a
    # change that updates many of them is routine.
    num_changed = len([f for f in lines
                       if f[0] not in ('A', 'D') and f[1] in counted
                       and not is_golden_file(f[1])])

    if (args.report):
        print("Added {} (limit: {})".format(num_added, file_add_limit))
        for name in added:
            print("   ", name)
        print("Deleted {} (limit: none)".format(num_deleted))
        for name in deleted:
            print("   ", name)
        print("Changed {} (limit: {})".format(num_changed, file_change_limit))

    # Check: num added
    if num_added > file_add_limit:
        msg = "too many files added: {} vs limit {}".format(num_added,
                                                            file_add_limit)
        error(msg)

    # Check: num changed
    if num_changed > file_change_limit:
        msg = "too many files changed: {} vs limit {}".format(num_changed,
                                                              file_change_limit)
        error(msg)

    # Check: blocked files
    for status, name in lines:
        if is_blocked(name, args):
            msg = "File name is blocked: {}".format(name)
            error(msg)

    # Check: blocked content
    for status, name in lines:
        if status != 'D': # deleted are always ok
            check_content(name, args)

    print("Passed")


if __name__ == "__main__":
    if hook_name == 'commit-msg':
        commit_msg(sys.argv[1])
    elif hook_name == 'pre-push':
        pre_push(sys.argv[1], sys.argv[2])
    else:
        args = parse_args(sys.argv[1:])
        main(args)
