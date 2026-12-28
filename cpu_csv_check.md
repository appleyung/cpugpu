# CPU 規格欄位與資料檢查報告

本報告整理 `amd-cpus.csv` 與 `intel-cpus.csv` 的欄位結構，並提供可直接複製貼上至 Excel 的格式。

## 檔案: amd-cpus.csv

- **總欄位數**: 47
- **欄位名稱列表**:

| 欄位索引 | 欄位名稱 (Header) |
| :--- | :--- |
| 0 | `Name` |
| 1 | `Family` |
| 2 | `Series` |
| 3 | `Form Factor` |
| 4 | `# of CPU Cores` |
| 5 | `# of Threads` |
| 6 | `Max. Boost Clock` |
| 7 | `Base Clock` |
| 8 | `L2 Cache` |
| 9 | `L3 Cache` |
| 10 | `Default TDP` |
| 11 | `L1 Cache` |
| 12 | `AMD Configurable TDP (cTDP)` |
| 13 | `Processor Technology for CPU Cores` |
| 14 | `Unlocked for Overclocking` |
| 15 | `CPU Socket` |
| 16 | `Thermal Solution (PIB)` |
| 17 | `Recommended Cooler` |
| 18 | `Thermal Solution (MPK)` |
| 19 | `Max. Operating Temperature (Tjmax)` |
| 20 | `Launch Date` |
| 21 | `*OS Support` |
| 22 | `PCI Express® Version` |
| 23 | `System Memory Type` |
| 24 | `Memory Channels` |
| 25 | `System Memory Specification` |
| 26 | `Graphics Model` |
| 27 | `Graphics Core Count` |
| 28 | `Graphics Frequency` |
| 29 | `AMD Ryzen™ AI` |
| 30 | `Product ID Boxed` |
| 31 | `Product ID Tray` |
| 32 | `Product ID MPK` |
| 33 | `Supported Technologies` |
| 34 | `Former Codename` |
| 35 | `Graphics Boost Frequency` |
| 36 | `All Core Boost Speed` |
| 37 | `1kU Pricing` |
| 38 | `Default CPU Power` |
| 39 | `Platform` |
| 40 | `Socket Count` |
| 41 | `PCIe® Lanes` |
| 42 | `Per Socket Mem BW` |
| 43 | `AMD Infinity Guard` |
| 44 | `RAID Support` |
| 45 | `Workload Affinity` |
| 46 | `SourceUrl` |

### 資料範例 (前 5 筆)

以下為 CSV 原始格式，可直接複製貼上到 Excel：

```csv
Name,Family,Series,Form Factor,# of CPU Cores,# of Threads,Max. Boost Clock,Base Clock,L2 Cache,L3 Cache,Default TDP,L1 Cache,AMD Configurable TDP (cTDP),Processor Technology for CPU Cores,Unlocked for Overclocking,CPU Socket,Thermal Solution (PIB),Recommended Cooler,Thermal Solution (MPK),Max. Operating Temperature (Tjmax),Launch Date,*OS Support,PCI Express® Version,System Memory Type,Memory Channels,System Memory Specification,Graphics Model,Graphics Core Count,Graphics Frequency,AMD Ryzen™ AI,Product ID Boxed,Product ID Tray,Product ID MPK,Supported Technologies,Former Codename,Graphics Boost Frequency,All Core Boost Speed,1kU Pricing,Default CPU Power,Platform,Socket Count,PCIe® Lanes,Per Socket Mem BW,AMD Infinity Guard,RAID Support,Workload Affinity,SourceUrl
Sempron™ 3850 APU with Radeon™ R3 Series,Sempron,Sempron Quad-Core APU,Desktops,4,4,,1.3 GHz,2 MB,,25W,256 KB,,28nm,No,AM1,,,,90°C,,,,DDR3,1,Up to 1600 MT/s,AMD Radeon™ R3 Graphics,,450 MHz,,SD3850JAHMBOX,SD3850JAH44HM,,"Virtualization , AES , Catalyst Software , Switchable Graphics , The Vulkan® API , AMD Elite Experiences , AMD Enduro™ Technology , IOMMU v2.0 , Per Core Power Gating (CC6) , AMD PowerNow!™ , Unified Video Decoder (UVD) , Video Code Engine (VCE) , Enhanced Virus Protection , AMD App Acceleration , AMD HD3D Technology , DirectX® 12 Technology , FMA4 , AVX",Sempron,,,,,,,,,,,,https://www.amd.com/en/support/downloads/drivers.html/processors/sempron/sempron-quad-core-apu/sempron-3850-apu-with-radeon-r3-series.html
Sempron™ 2650 APU with Radeon™ R3 Series,Sempron,Sempron Dual-Core APU,Desktops,2,2,,1.45 GHz,1 MB,,25W,128 KB,,28nm,No,AM1,,,,90°C,,,,DDR3,1,Up to 1333 MT/s,AMD Radeon™ R3 Graphics,,400 MHz,,SD2650JAHMBOX,SD2650JAH23HM,,"Virtualization , AES , Catalyst Software , Switchable Graphics , The Vulkan® API , AMD Elite Experiences , AMD Enduro™ Technology , IOMMU v2.0 , Per Core Power Gating (CC6) , AMD PowerNow!™ , Unified Video Decoder (UVD) , Video Code Engine (VCE) , Enhanced Virus Protection , AMD App Acceleration , AMD HD3D Technology , DirectX® 12 Technology , FMA4 , AVX",Sempron,,,,,,,,,,,,https://www.amd.com/en/support/downloads/drivers.html/processors/sempron/sempron-dual-core-apu/sempron-2650-apu-with-radeon-r3-series.html
AMD 3015Ce,AMD,AMD 3000 Series,"Laptops , Desktops",2,4,Up to 2.3 GHz,1.2 GHz,1 MB,4 MB,6W,,,14nm,No,FT5,,,,105°C,4/29/2021,ChromeOS,PCIe® 3.0,DDR4,1,Up to 1600 MT/s,Radeon™  Graphics,3,600 MHz,,,AM301CBRP2OFJ,,,,,,,,,,,,,,,
AMD 3015e,AMD,AMD 3000 Series,"Laptops , Desktops",2,4,Up to 2.3 GHz,1.2 GHz,1 MB,4 MB,6W,,,14nm,No,FT5,,,,105°C,7/6/2020,"Windows 11 - 64-Bit Edition , Windows 10 - 64-Bit Edition , RHEL x86 64-Bit , Ubuntu x86 64-Bit",PCIe® 3.0,DDR4,1,Up to 1600 MT/s,AMD Radeon™ Graphics,3,600 MHz,,,AM3015BRP2OFJ,,,Pollock,,,,,,,,,,,,https://www.amd.com/en/support/downloads/drivers.html/processors/amd/amd-3000-series/amd-3015e.html
AMD 3020e,AMD,AMD 3000 Series,"Laptops , Desktops",2,2,Up to 2.6 GHz,1.2 GHz,1 MB,4 MB,6W,,,14nm,,,,,,,1/6/2020,"Windows 11 - 64-Bit Edition , Windows 10 - 64-Bit Edition , RHEL x86 64-Bit , Ubuntu x86 64-Bit",PCIe® 3.0,DDR4,2,Up to 2400 MT/s,AMD Radeon™ Graphics,3,1000 MHz,,,YM3020C7T2OFG​,,,Dali,,,,,,,,,,,,
```

## 檔案: intel-cpus.csv

- **總欄位數**: 280
- **欄位名稱列表**:

| 欄位索引 | 欄位名稱 (Header) |
| :--- | :--- |
| 0 | `CpuId` |
| 1 | `CpuName` |
| 2 | `# of AVX-512 FMA Units` |
| 3 | `# of Displays Supported ‡` |
| 4 | `# of Displays Supported‡` |
| 5 | `# of Efficient-cores` |
| 6 | `# of Low Power Efficient-cores` |
| 7 | `# of Performance-cores` |
| 8 | `# of Processing Die Transistors` |
| 9 | `# of QPI Links` |
| 10 | `# of USB Ports` |
| 11 | `4G WiMAX Wireless Technology` |
| 12 | `4K Support` |
| 13 | `Additional Information` |
| 14 | `AI Datatype Support on CPU` |
| 15 | `AI Datatype Support on GPU` |
| 16 | `AI Datatype Support on NPU` |
| 17 | `AI Software Frameworks Supported by CPU` |
| 18 | `AI Software Frameworks Supported by GPU` |
| 19 | `AI Software Frameworks Supported by NPU` |
| 20 | `All Core Turbo Frequency` |
| 21 | `Anti-Theft Technology` |
| 22 | `AV1 Encode/Decode` |
| 23 | `Baseband Functions` |
| 24 | `Burst Frequency` |
| 25 | `Bus Speed` |
| 26 | `Cache` |
| 27 | `Chipset / PCH PCIe Revision` |
| 28 | `Code Name` |
| 29 | `Compute Units` |
| 30 | `Configurable TDP-down` |
| 31 | `Configurable TDP-down Base Frequency` |
| 32 | `Configurable TDP-up` |
| 33 | `Configurable TDP-up Base Frequency` |
| 34 | `CPU Lithography` |
| 35 | `Datasheet` |
| 36 | `Default Maximum Enclave Page Cache (EPC) Size for Intel® SGX` |
| 37 | `Description` |
| 38 | `Device ID` |
| 39 | `Direct Media Interface (DMI) Revision` |
| 40 | `DirectX* Support` |
| 41 | `DTS Max` |
| 42 | `ECC Memory Supported ‡` |
| 43 | `eDRAM` |
| 44 | `Efficient-core Base Frequency` |
| 45 | `Efficient-core Max Turbo Frequency` |
| 46 | `Embedded Options Available` |
| 47 | `End of Interactive Support Date` |
| 48 | `End of Servicing Updates Date` |
| 49 | `Enhanced Intel SpeedStep® Technology` |
| 50 | `Execute Disable Bit ‡` |
| 51 | `Execution Units` |
| 52 | `Expected Discontinuance` |
| 53 | `Extended Temperature Options` |
| 54 | `FSB Parity` |
| 55 | `Functional Safety (FuSa) Documentation Available` |
| 56 | `General Purpose IO` |
| 57 | `GPU Name‡` |
| 58 | `GPU Peak TOPS (Int8)` |
| 59 | `Graphics Base Clock` |
| 60 | `Graphics Base Frequency` |
| 61 | `Graphics Burst Frequency` |
| 62 | `Graphics Max Dynamic Clock` |
| 63 | `Graphics Max Dynamic Frequency` |
| 64 | `Graphics Memory Bandwidth` |
| 65 | `Graphics Memory Interface` |
| 66 | `Graphics Name‡` |
| 67 | `Graphics Output` |
| 68 | `Graphics Output‡` |
| 69 | `Graphics Video Max Memory` |
| 70 | `H.264 Hardware Encode/Decode` |
| 71 | `H.265 (HEVC) Hardware Encode/Decode` |
| 72 | `H.266 (VVC) Hardware Encode/Decode` |
| 73 | `High Priority Core Frequency` |
| 74 | `High Priority Cores` |
| 75 | `Idle States` |
| 76 | `Included Items` |
| 77 | `Instruction Set` |
| 78 | `Instruction Set Extensions` |
| 79 | `Integrated IDE` |
| 80 | `Integrated Intel® Omni-Path Architecture (Intel® OPA)` |
| 81 | `Integrated Intel® QuickAssist Technology` |
| 82 | `Integrated LAN` |
| 83 | `Integrated Wireless‡` |
| 84 | `Intel SpeedStep® Max Frequency` |
| 85 | `Intel vPro® Eligibility ‡` |
| 86 | `Intel® 64 ‡` |
| 87 | `Intel® AC97 Technology` |
| 88 | `Intel® Active Management Technology (AMT) ‡` |
| 89 | `Intel® Adaptive Boost Technology` |
| 90 | `Intel® Adaptix™ Technology` |
| 91 | `Intel® Advanced Matrix Extensions (AMX)` |
| 92 | `Intel® AES New Instructions` |
| 93 | `Intel® Boot Guard` |
| 94 | `Intel® Clear Video HD Technology` |
| 95 | `Intel® Clear Video Technology` |
| 96 | `Intel® Control-Flow Enforcement Technology` |
| 97 | `Intel® Crypto Acceleration` |
| 98 | `Intel® Data Streaming Accelerator (DSA)` |
| 99 | `Intel® Deep Learning Boost (Intel® DL Boost) on CPU` |
| 100 | `Intel® Deep Learning Boost (Intel® DL Boost) on GPU` |
| 101 | `Intel® Demand Based Switching` |
| 102 | `Intel® Dynamic Load Balancer (DLB)` |
| 103 | `Intel® Fast Memory Access` |
| 104 | `Intel® Flex Memory Access` |
| 105 | `Intel® Flexible Display Interface (Intel® FDI)` |
| 106 | `Intel® Gaussian & Neural Accelerator` |
| 107 | `Intel® Hardware Shield Eligibility ‡` |
| 108 | `Intel® HD Audio Technology` |
| 109 | `Intel® High Definition Audio` |
| 110 | `Intel® Hyper-Threading Technology ‡` |
| 111 | `Intel® I/O Acceleration Technology` |
| 112 | `Intel® Identity Protection Technology ‡` |
| 113 | `Intel® Image Processing Unit` |
| 114 | `Intel® In-memory Analytics Accelerator (IAA)` |
| 115 | `Intel® Instruction Replay Technology` |
| 116 | `Intel® InTru™ 3D Technology` |
| 117 | `Intel® Matrix Storage Technology` |
| 118 | `Intel® ME Firmware Version` |
| 119 | `Intel® Memory Protection Extensions (Intel® MPX)` |
| 120 | `Intel® My WiFi Technology` |
| 121 | `Intel® On Demand Activation Model` |
| 122 | `Intel® One-Click Recovery ‡` |
| 123 | `Intel® Optane™ Memory Supported ‡` |
| 124 | `Intel® Optane™ Persistent Memory Supported` |
| 125 | `Intel® OS Guard` |
| 126 | `Intel® Partner Security Engine ‡` |
| 127 | `Intel® Platform Firmware Resilience Support` |
| 128 | `Intel® Quick Resume Technology` |
| 129 | `Intel® Quick Sync Video` |
| 130 | `Intel® QuickAssist Software Acceleration` |
| 131 | `Intel® QuickAssist Technology (QAT)` |
| 132 | `Intel® Quiet System Technology` |
| 133 | `Intel® Rapid Storage Technology` |
| 134 | `Intel® Remote Platform Erase (RPE) ‡` |
| 135 | `Intel® Resource Director Technology (Intel® RDT)` |
| 136 | `Intel® Run Sure Technology` |
| 137 | `Intel® Smart Connect Technology` |
| 138 | `Intel® Smart Idle Technology` |
| 139 | `Intel® Smart Response Technology` |
| 140 | `Intel® Smart Sound Technology` |
| 141 | `Intel® Software Guard Extensions (Intel® SGX)` |
| 142 | `Intel® Speed Select Technology - Base Frequency` |
| 143 | `Intel® Speed Select Technology - Performance Profile` |
| 144 | `Intel® Speed Select Technology – Core Power` |
| 145 | `Intel® Speed Select Technology – Turbo Frequency` |
| 146 | `Intel® Speed Shift Technology` |
| 147 | `Intel® Stable IT Platform Program (SIPP)` |
| 148 | `Intel® Standard Manageability (ISM) ‡` |
| 149 | `Intel® Thermal Velocity Boost` |
| 150 | `Intel® Thermal Velocity Boost Frequency` |
| 151 | `Intel® Thermal Velocity Boost Temperature` |
| 152 | `Intel® Thread Director` |
| 153 | `Intel® Threat Detection Technology (TDT)` |
| 154 | `Intel® Thunderbolt™ 4` |
| 155 | `Intel® Time Coordinated Computing (Intel® TCC)‡` |
| 156 | `Intel® Total Memory Encryption` |
| 157 | `Intel® Total Memory Encryption - Multi Key` |
| 158 | `Intel® Transactional Synchronization Extensions` |
| 159 | `Intel® Trust Domain Extensions (Intel® TDX)` |
| 160 | `Intel® Trusted Execution Technology ‡` |
| 161 | `Intel® Turbo Boost Max Technology 3.0 Frequency ‡` |
| 162 | `Intel® Turbo Boost Max Technology 3.0 ‡` |
| 163 | `Intel® Turbo Boost Technology 2.0 Frequency‡` |
| 164 | `Intel® Turbo Boost Technology ‡` |
| 165 | `Intel® UPI Speed` |
| 166 | `Intel® Virtual RAID on CPU (Intel® VROC) Activation Options` |
| 167 | `Intel® Virtual RAID on CPU (Intel® VROC) Available` |
| 168 | `Intel® Virtualization Technology (VT-x) ‡` |
| 169 | `Intel® Virtualization Technology for Directed I/O (VT-d) ‡` |
| 170 | `Intel® Virtualization Technology for Itanium (VT-i)` |
| 171 | `Intel® Virtualization Technology with Redirect Protection (VT-rp) ‡` |
| 172 | `Intel® Volume Management Device (VMD)` |
| 173 | `Intel® vRAN Boost` |
| 174 | `Intel® VT-x with Extended Page Tables (EPT) ‡` |
| 175 | `Intel® Wake on Voice` |
| 176 | `Interfaces Supported` |
| 177 | `Launch Date` |
| 178 | `Lithography` |
| 179 | `Low Power Efficient-core Base Frequency` |
| 180 | `Low Power Efficient-core Max Turbo Frequency` |
| 181 | `Low Priority Core Frequency` |
| 182 | `Low Priority Cores` |
| 183 | `Macrovision* License Required` |
| 184 | `Marketing Status` |
| 185 | `Max # of DMI Lanes` |
| 186 | `Max # of Memory Channels` |
| 187 | `Max # of PCI Express Lanes` |
| 188 | `Max # of SATA 6.0 Gb/s Ports` |
| 189 | `Max # of UPI Links` |
| 190 | `Max CPU Configuration` |
| 191 | `Max Frequency` |
| 192 | `Max Memory Bandwidth` |
| 193 | `Max Memory Size (dependent on memory type)` |
| 194 | `Max Operating Temperature` |
| 195 | `Max Refresh Rate` |
| 196 | `Max Resolution (DP)‡` |
| 197 | `Max Resolution (eDP - Integrated Flat Panel)‡` |
| 198 | `Max Resolution (HDMI)‡` |
| 199 | `Max Resolution (VGA)‡` |
| 200 | `Max Turbo Frequency` |
| 201 | `Maximum Assured Frequency` |
| 202 | `Maximum Assured Power` |
| 203 | `Maximum High Bandwidth Memory (HBM)†` |
| 204 | `Maximum Memory Speed` |
| 205 | `Maximum Turbo Power` |
| 206 | `Memory Types` |
| 207 | `Microprocessor PCIe Revision` |
| 208 | `Minimum Assured Frequency` |
| 209 | `Minimum Assured Power` |
| 210 | `Minimum Operating Temperature` |
| 211 | `MIPI SoundWire*` |
| 212 | `Mode-based Execute Control (MBEC)` |
| 213 | `Multi-Format Codec Engines` |
| 214 | `NPU Name‡` |
| 215 | `NPU Peak TOPS (Int8)` |
| 216 | `OpenCL* Support` |
| 217 | `OpenGL* Support` |
| 218 | `Overall Peak TOPS (Int8)` |
| 219 | `Package Carrier` |
| 220 | `Package Size` |
| 221 | `PCI Express Configurations ‡` |
| 222 | `PCI Express Revision` |
| 223 | `PCI Support` |
| 224 | `Performance-core Base Frequency` |
| 225 | `Performance-core Max Turbo Frequency` |
| 226 | `Physical Address Extensions` |
| 227 | `Processing Die Size` |
| 228 | `Processor Base Frequency` |
| 229 | `Processor Base Power` |
| 230 | `Processor Number` |
| 231 | `Product Brief` |
| 232 | `Product Collection` |
| 233 | `Product Tuning (Embedded Uses)` |
| 234 | `Protocol Stack` |
| 235 | `Ray Tracing` |
| 236 | `Recommended Customer Price` |
| 237 | `RF Transceiver` |
| 238 | `RF Transceiver Functions` |
| 239 | `Scalability` |
| 240 | `Scenario Design Power (SDP)` |
| 241 | `Secure Boot` |
| 242 | `Secure Key` |
| 243 | `Servicing Status` |
| 244 | `Sockets Supported` |
| 245 | `Sparsity Support` |
| 246 | `Supply Status` |
| 247 | `Supported FSBs` |
| 248 | `TCASE` |
| 249 | `TDP` |
| 250 | `Thermal Monitoring Technologies` |
| 251 | `Thermal Solution Specification` |
| 252 | `TJUNCTION` |
| 253 | `Total # of SATA Ports` |
| 254 | `Total Cores` |
| 255 | `Total L2 Cache` |
| 256 | `Total Threads` |
| 257 | `UART` |
| 258 | `USB Configuration` |
| 259 | `USB Revision` |
| 260 | `Use Conditions` |
| 261 | `Vertical Segment` |
| 262 | `VID Voltage Range` |
| 263 | `VP9 Bitstream & Decoding` |
| 264 | `Vulkan* Support` |
| 265 | `Warranty Period` |
| 266 | `Windows Studio Effects Support` |
| 267 | `Xe-cores` |
| 268 | `SourceUrl` |
| 269 | `# of MIPI Lanes & Ports` |
| 270 | `Brief Document` |
| 271 | `Configurable TDP Range` |
| 272 | `GPU Lithography` |
| 273 | `Intel® Image Processing Unit Version` |
| 274 | `Intel® Media Transcode Accelerator` |
| 275 | `Intel® Secure Key` |
| 276 | `Max Resolution (IPU)` |
| 277 | `Mobile Industry Processor Interface (MIPI)` |
| 278 | `Priority Core Turbo (PCT) Technology – Max PCT core frequency` |
| 279 | `Priority Core Turbo (PCT) Technology – Max PCT cores` |

### 資料範例 (前 5 筆)

以下為 CSV 原始格式，可直接複製貼上到 Excel：

```csv
CpuId,CpuName,# of AVX-512 FMA Units,# of Displays Supported ‡,# of Displays Supported‡,# of Efficient-cores,# of Low Power Efficient-cores,# of Performance-cores,# of Processing Die Transistors,# of QPI Links,# of USB Ports,4G WiMAX Wireless Technology,4K Support,Additional Information,AI Datatype Support on CPU,AI Datatype Support on GPU,AI Datatype Support on NPU,AI Software Frameworks Supported by CPU,AI Software Frameworks Supported by GPU,AI Software Frameworks Supported by NPU,All Core Turbo Frequency,Anti-Theft Technology,AV1 Encode/Decode,Baseband Functions,Burst Frequency,Bus Speed,Cache,Chipset / PCH PCIe Revision,Code Name,Compute Units,Configurable TDP-down,Configurable TDP-down Base Frequency,Configurable TDP-up,Configurable TDP-up Base Frequency,CPU Lithography,Datasheet,Default Maximum Enclave Page Cache (EPC) Size for Intel® SGX,Description,Device ID,Direct Media Interface (DMI) Revision,DirectX* Support,DTS Max,ECC Memory Supported ‡,eDRAM,Efficient-core Base Frequency,Efficient-core Max Turbo Frequency,Embedded Options Available,End of Interactive Support Date,End of Servicing Updates Date,Enhanced Intel SpeedStep® Technology,Execute Disable Bit ‡,Execution Units,Expected Discontinuance,Extended Temperature Options,FSB Parity,Functional Safety (FuSa) Documentation Available,General Purpose IO,GPU Name‡,GPU Peak TOPS (Int8),Graphics Base Clock,Graphics Base Frequency,Graphics Burst Frequency,Graphics Max Dynamic Clock,Graphics Max Dynamic Frequency,Graphics Memory Bandwidth,Graphics Memory Interface,Graphics Name‡,Graphics Output,Graphics Output‡,Graphics Video Max Memory,H.264 Hardware Encode/Decode,H.265 (HEVC) Hardware Encode/Decode,H.266 (VVC) Hardware Encode/Decode,High Priority Core Frequency,High Priority Cores,Idle States,Included Items,Instruction Set,Instruction Set Extensions,Integrated IDE,Integrated Intel® Omni-Path Architecture (Intel® OPA),Integrated Intel® QuickAssist Technology,Integrated LAN,Integrated Wireless‡,Intel SpeedStep® Max Frequency,Intel vPro® Eligibility ‡,Intel® 64 ‡,Intel® AC97 Technology,Intel® Active Management Technology (AMT) ‡,Intel® Adaptive Boost Technology,Intel® Adaptix™ Technology,Intel® Advanced Matrix Extensions (AMX),Intel® AES New Instructions,Intel® Boot Guard,Intel® Clear Video HD Technology,Intel® Clear Video Technology,Intel® Control-Flow Enforcement Technology,Intel® Crypto Acceleration,Intel® Data Streaming Accelerator (DSA),Intel® Deep Learning Boost (Intel® DL Boost) on CPU,Intel® Deep Learning Boost (Intel® DL Boost) on GPU,Intel® Demand Based Switching,Intel® Dynamic Load Balancer (DLB),Intel® Fast Memory Access,Intel® Flex Memory Access,Intel® Flexible Display Interface (Intel® FDI),Intel® Gaussian & Neural Accelerator,Intel® Hardware Shield Eligibility ‡,Intel® HD Audio Technology,Intel® High Definition Audio,Intel® Hyper-Threading Technology ‡,Intel® I/O Acceleration Technology,Intel® Identity Protection Technology ‡,Intel® Image Processing Unit,Intel® In-memory Analytics Accelerator (IAA),Intel® Instruction Replay Technology,Intel® InTru™ 3D Technology,Intel® Matrix Storage Technology,Intel® ME Firmware Version,Intel® Memory Protection Extensions (Intel® MPX),Intel® My WiFi Technology,Intel® On Demand Activation Model,Intel® One-Click Recovery ‡,Intel® Optane™ Memory Supported ‡,Intel® Optane™ Persistent Memory Supported,Intel® OS Guard,Intel® Partner Security Engine ‡,Intel® Platform Firmware Resilience Support,Intel® Quick Resume Technology,Intel® Quick Sync Video,Intel® QuickAssist Software Acceleration,Intel® QuickAssist Technology (QAT),Intel® Quiet System Technology,Intel® Rapid Storage Technology,Intel® Remote Platform Erase (RPE) ‡,Intel® Resource Director Technology (Intel® RDT),Intel® Run Sure Technology,Intel® Smart Connect Technology,Intel® Smart Idle Technology,Intel® Smart Response Technology,Intel® Smart Sound Technology,Intel® Software Guard Extensions (Intel® SGX),Intel® Speed Select Technology - Base Frequency,Intel® Speed Select Technology - Performance Profile,Intel® Speed Select Technology – Core Power,Intel® Speed Select Technology – Turbo Frequency,Intel® Speed Shift Technology,Intel® Stable IT Platform Program (SIPP),Intel® Standard Manageability (ISM) ‡,Intel® Thermal Velocity Boost,Intel® Thermal Velocity Boost Frequency,Intel® Thermal Velocity Boost Temperature,Intel® Thread Director,Intel® Threat Detection Technology (TDT),Intel® Thunderbolt™ 4,Intel® Time Coordinated Computing (Intel® TCC)‡,Intel® Total Memory Encryption,Intel® Total Memory Encryption - Multi Key,Intel® Transactional Synchronization Extensions,Intel® Trust Domain Extensions (Intel® TDX),Intel® Trusted Execution Technology ‡,Intel® Turbo Boost Max Technology 3.0 Frequency ‡,Intel® Turbo Boost Max Technology 3.0 ‡,Intel® Turbo Boost Technology 2.0 Frequency‡,Intel® Turbo Boost Technology ‡,Intel® UPI Speed,Intel® Virtual RAID on CPU (Intel® VROC) Activation Options,Intel® Virtual RAID on CPU (Intel® VROC) Available,Intel® Virtualization Technology (VT-x) ‡,Intel® Virtualization Technology for Directed I/O (VT-d) ‡,Intel® Virtualization Technology for Itanium (VT-i),Intel® Virtualization Technology with Redirect Protection (VT-rp) ‡,Intel® Volume Management Device (VMD),Intel® vRAN Boost,Intel® VT-x with Extended Page Tables (EPT) ‡,Intel® Wake on Voice,Interfaces Supported,Launch Date,Lithography,Low Power Efficient-core Base Frequency,Low Power Efficient-core Max Turbo Frequency,Low Priority Core Frequency,Low Priority Cores,Macrovision* License Required,Marketing Status,Max # of DMI Lanes,Max # of Memory Channels,Max # of PCI Express Lanes,Max # of SATA 6.0 Gb/s Ports,Max # of UPI Links,Max CPU Configuration,Max Frequency,Max Memory Bandwidth,Max Memory Size (dependent on memory type),Max Operating Temperature,Max Refresh Rate,Max Resolution (DP)‡,Max Resolution (eDP - Integrated Flat Panel)‡,Max Resolution (HDMI)‡,Max Resolution (VGA)‡,Max Turbo Frequency,Maximum Assured Frequency,Maximum Assured Power,Maximum High Bandwidth Memory (HBM)†,Maximum Memory Speed,Maximum Turbo Power,Memory Types,Microprocessor PCIe Revision,Minimum Assured Frequency,Minimum Assured Power,Minimum Operating Temperature,MIPI SoundWire*,Mode-based Execute Control (MBEC),Multi-Format Codec Engines,NPU Name‡,NPU Peak TOPS (Int8),OpenCL* Support,OpenGL* Support,Overall Peak TOPS (Int8),Package Carrier,Package Size,PCI Express Configurations ‡,PCI Express Revision,PCI Support,Performance-core Base Frequency,Performance-core Max Turbo Frequency,Physical Address Extensions,Processing Die Size,Processor Base Frequency,Processor Base Power,Processor Number,Product Brief,Product Collection,Product Tuning (Embedded Uses),Protocol Stack,Ray Tracing,Recommended Customer Price,RF Transceiver,RF Transceiver Functions,Scalability,Scenario Design Power (SDP),Secure Boot,Secure Key,Servicing Status,Sockets Supported,Sparsity Support,Supply Status,Supported FSBs,TCASE,TDP,Thermal Monitoring Technologies,Thermal Solution Specification,TJUNCTION,Total # of SATA Ports,Total Cores,Total L2 Cache,Total Threads,UART,USB Configuration,USB Revision,Use Conditions,Vertical Segment,VID Voltage Range,VP9 Bitstream & Decoding,Vulkan* Support,Warranty Period,Windows Studio Effects Support,Xe-cores,SourceUrl,# of MIPI Lanes & Ports,Brief Document,Configurable TDP Range,GPU Lithography,Intel® Image Processing Unit Version,Intel® Media Transcode Accelerator,Intel® Secure Key,Max Resolution (IPU),Mobile Industry Processor Interface (MIPI),Priority Core Turbo (PCT) Technology – Max PCT core frequency,Priority Core Turbo (PCT) Technology – Max PCT cores
241070,Intel® Core™ Ultra 5 Processor 225,,4,,4,0,6,,,,,,,,,,OpenVINO™. WindowsML. DirectML. ONNX RT. WebNN,OpenVINO™. WindowsML. DirectML. ONNX RT. WebGPU,OpenVINO™. WindowsML. DirectML. ONNX RT. WebNN,,,Yes,,,,20 MB Intel® Smart Cache,,Products formerly Arrow Lake,,,,,,TSMC N3B,View now,,,0x7D67,4,12,,No,,2.7 GHz,4.4 GHz,Yes,,,Yes,Yes,,,,,,,Intel® Graphics,4,,300 MHz,,,1.8 GHz,,,,eDP1.4b. DP 2.1 UHBR20. HDMI 2.1 FRL,,,Yes,Yes,,,,Yes,,64-bit,Intel® SSE4.1. Intel® SSE4.2. Intel® AVX2,,,,,,,,Yes,,No,,,,Yes,Yes,,,Yes,,,Yes,Yes,,,,,,3.5,,,,No,,,,,,,,,,,,No,,,Yes,,,,Yes,,,,,No,,,,,,,,,,,,Yes,No,Yes,,,,Yes,Yes,Yes,,,No,,,Yes,,,,2.0,,,,Yes,Yes,,No,Yes,,Yes,,,Q1'25,,,,,,,Launched,8,2,24,,,,,,256 GB,105 °C,,7680 x 4320 @ 60Hz,3840 x 2400 @ 120Hz,4096 x 2304 @ 60Hz (HDMI 2.1 TMDS) 7680 x 4320 @ 60Hz (HDMI 2.1 FRL),,4.9 GHz,,,,,121 W,Up to DDR5 6400 MT/s,,,,,,Yes,,Intel® AI Boost,13,3,4.5,23,,45 mm x 37.5 mm,Up to 1x16+2x4. 2x8+2x4. 1x8+4x4,5.0 and 4.0,,3.3 GHz,4.9 GHz,,,,65 W,225,,Intel® Core™ Ultra Processors (Series 2),,,,$183.00-$236.00,,,1S Only,,,,,FCLGA1851,Yes,,,,,Yes,PCG 2022C,,,10,22 MB,10,,,,PC/Client/Tablet,Desktop,,,,,Yes,2,https://intel.com/content/www/us/en/products/sku/241070/intel-core-ultra-5-processor-225-20m-cache-up-to-4-90-ghz/specifications.html,,,,,,,Yes,,,,
241069,Intel® Core™ Ultra 5 Processor 225F,,0,,4,0,6,,,,,,,,,,OpenVINO™. WindowsML. DirectML. ONNX RT. WebNN,,OpenVINO™. WindowsML. DirectML. ONNX RT. WebNN,,,,,,,20 MB Intel® Smart Cache,,Products formerly Arrow Lake,,,,,,TSMC N3B,View now,,,,4,,,No,,2.7 GHz,4.4 GHz,No,,,Yes,Yes,,,,,,,,,,,,,,,,,n/a,,,,,,,,Yes,,64-bit,Intel® SSE4.1. Intel® SSE4.2. Intel® AVX2,,,,,,,,Yes,,No,,,,Yes,Yes,,,Yes,,,Yes,,,,,,,3.5,,,,No,,,,,,,,,,,,No,,,Yes,,,,No,,,,,No,,,,,,,,,,,,Yes,No,Yes,,,,Yes,Yes,No,,,No,,,Yes,,,,2.0,,,,Yes,Yes,,No,Yes,,Yes,,,Q1'25,,,,,,,Launched,8,2,24,,,,,,256 GB,105 °C,,,,,,4.9 GHz,,,,,121 W,Up to DDR5 6400 MT/s,,,,,,Yes,,Intel® AI Boost,13,,,19,,45 mm x 37.5 mm,Up to 1x16+2x4. 2x8+2x4. 1x8+4x4,5.0 and 4.0,,3.3 GHz,4.9 GHz,,,,65 W,225F,,Intel® Core™ Ultra Processors (Series 2),,,,$165.00-$221.00,,,1S Only,,,,,FCLGA1851,Yes,,,,,Yes,PCG 2022C,,,10,22 MB,10,,,,PC/Client/Tablet,Desktop,,,,,Yes,0,https://intel.com/content/www/us/en/products/sku/241069/intel-core-ultra-5-processor-225f-20m-cache-up-to-4-90-ghz/specifications.html,,,,,,,Yes,,,,
241749,Intel® Core™ Ultra 5 Processor 225H,,4,,8,2,4,,,,,,,,,,OpenVINO™. WindowsML. ONNX RT. DirectML. WebNN,OpenVINO™. WindowsML. DirectML. ONNX RT. WebGPU,OpenVINO™. WindowsML. DirectML. ONNX RT. WebNN,,,Yes,,,,18 MB Intel® Smart Cache,,Products formerly Arrow Lake,,,,,,TSMC N3B,View now,,,0x7D51,,12.2,,No,,1.3 GHz,4.3 GHz,Yes,,,Yes,Yes,,,,,,,Intel® Arc™ 130T GPU,63,,,,,2.2 GHz,,,,eDP1.4b. DP 2.1 UHBR20. HDMI 2.1 FRL,,,Yes,Yes,,,,,,64-bit,Intel® SSE4.1. Intel® SSE4.2. Intel® AVX2,,,,,,,,Yes,,No,,Yes,,Yes,Yes,,,Yes,,,Yes,Yes,,,,,,3.5,,,Yes,No,,,,,,,,,,,,No,,,Yes,,,,Yes,,,,,No,,,,,,Yes,,,,,,Yes,No,Yes,,,,Yes,Yes,Yes,,,No,,,Yes,,Yes,,2.0,,,,Yes,Yes,,No,Yes,,Yes,Yes,,Q1'25,,700 MHz,2.5 GHz,,,,Launched,,2,28,,,,,,128 GB,110 °C,,7680 x 4320 @ 60Hz,3840 x 2400 @ 120Hz,4096 x 2304 @ 60Hz (HDMI 2.1 TMDS) 7680 x 4320 @ 60Hz (HDMI 2.1 FRL),,4.9 GHz,,,,,115 W,Up to LPDDR5/X 8400 MT/s Up to DDR5 6400 MT/s,,,20 W,,,Yes,,Intel® AI Boost,13,3.0,4.6,83,,50 mm x 25 mm,1x8 5.0 + 3x4 4.0 + 2x4 (x1.x2.x4) 4.0,5.0 and 4.0,,1.7 GHz,4.9 GHz,,,,28 W,225H,,Intel® Core™ Ultra Processors (Series 2),Yes,,,,,,,,,,,FCBGA2049,Yes,,,,,Yes,,,,14,,14,,,,PC/Client/Tablet,Mobile,,,,,Yes,7,https://intel.com/content/www/us/en/products/sku/241749/intel-core-ultra-5-processor-225h-18m-cache-up-to-4-90-ghz/specifications.html,,,,,6.0,,Yes,,,,
241870,Intel® Core™ Ultra 5 Processor 225T,,4,,4,0,6,,,,,,,,,,OpenVINO™. WindowsML. DirectML. ONNX RT. WebNN,OpenVINO™. WindowsML. DirectML. ONNX RT. WebGPU,OpenVINO™. WindowsML. DirectML. ONNX RT. WebNN,,,Yes,,,,20 MB Intel® Smart Cache,,Products formerly Arrow Lake,,,,,,TSMC N3B,View now,,,0x7D67,4,12,,No,,1.9 GHz,4.4 GHz,Yes,,,Yes,Yes,,,,,,,Intel® Graphics,4,,300 MHz,,,1.8 GHz,,,,eDP1.4b. DP 2.1 UHBR20. HDMI 2.1 FRL,,,Yes,Yes,,,,Yes,,64-bit,Intel® SSE4.1. Intel® SSE4.2. Intel® AVX2,,,,,,,,Yes,,No,,,,Yes,Yes,,,Yes,,,Yes,Yes,,,,,,3.5,,,,No,,,,,,,,,,,,No,,,Yes,,,,Yes,,,,,No,,,,,,,,,,,,Yes,No,Yes,,,,Yes,Yes,Yes,,,No,,,Yes,,,,2.0,,,,Yes,Yes,,No,Yes,,Yes,,,Q1'25,,,,,,,Launched,8,2,24,,,,,,256 GB,105 °C,,7680 x 4320 @ 60Hz,3840 x 2400 @ 120Hz,4096 x 2304 @ 60Hz (HDMI 2.1 TMDS) 7680 x 4320 @ 60Hz (HDMI 2.1 FRL),,4.9 GHz,,,,,114 W,Up to DDR5 6400 MT/s,,,,,,Yes,,Intel® AI Boost,13,3,4.5,23,,45 mm x 37.5 mm,Up to 1x16+2x4. 2x8+2x4. 1x8+4x4,5.0 and 4.0,,2.5 GHz,4.9 GHz,,,,35 W,225T,,Intel® Core™ Ultra Processors (Series 2),,,,$266.00,,,1S Only,,,,,FCLGA1851,Yes,,,,,Yes,PCG 2022D,,,10,22 MB,10,,,,PC/Client/Tablet,Desktop,,,,,Yes,2,https://intel.com/content/www/us/en/products/sku/241870/intel-core-ultra-5-processor-225t-20m-cache-up-to-4-90-ghz/specifications.html,,,,,,,Yes,,,,
241861,Intel® Core™ Ultra 5 Processor 225U,,4,,8,2,2,,,,,,,,,,OpenVINO™. WindowsML. ONNX RT,OpenVINO™. WindowsML. DirectML. ONNX RT. WebGPU,OpenVINO™. WindowsML. DirectML. ONNX RT,,,Yes,,,,12 MB Intel® Smart Cache,,Products formerly Arrow Lake,,,,,,Intel 3,View now,,,0x7D41,,12.2,,No,,1.3 GHz,3.8 GHz,Yes,,,Yes,Yes,,,,,,,Intel® Graphics,8,,,,,2 GHz,,,,eDP1.4b. DP 2.1 UHBR20. HDMI 2.1 FRL,,,Yes,Yes,,,,,,64-bit,Intel® SSE4.1. Intel® SSE4.2. Intel® AVX2,,,,,,,,Yes,,No,,Yes,,Yes,Yes,,,Yes,,,Yes,Yes,,,,,,3.5,,,Yes,Yes,,,,,,,,,,,,No,,,Yes,,,,Yes,,,,,No,,,,,,Yes,,,,,,Yes,No,Yes,,,,Yes,Yes,Yes,,,No,,,Yes,,No,,2.0,,,,Yes,Yes,,No,Yes,,Yes,Yes,,Q1'25,,700 MHz,2.4 GHz,,,,Launched,,2,20,,,,,,128 GB,110 °C,,7680 x 4320 @ 60Hz,3840 x 2400 @ 120Hz,4096 x 2304 @ 60Hz (HDMI 2.1 TMDS) 7680 x 4320 @ 60Hz (HDMI 2.1 FRL),,4.8 GHz,,,,,57 W,Up to LPDDR5/X 8400 MT/s Up to DDR5 6400 MT/s,,,12 W,,,Yes,,Intel® AI Boost,12,3.0,4.6,24,,50 mm x 25 mm,3x4 + 2x4 (x1.x2.x4),4.0,,1.5 GHz,4.8 GHz,,,,15 W,225U,,Intel® Core™ Ultra Processors (Series 2),Yes,,,,,,,,,,,FCBGA2049,Yes,,,,,Yes,,,,12,,14,,,,PC/Client/Tablet,Mobile,,,,,Yes,4,https://intel.com/content/www/us/en/products/sku/241861/intel-core-ultra-5-processor-225u-12m-cache-up-to-4-80-ghz/specifications.html,,,,,6.0,,Yes,,,,
```
