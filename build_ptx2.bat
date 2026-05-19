@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1
"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.8\bin\nvcc.exe" -ptx -std=c++14 -arch=sm_75 -I"G:\braingo\BAAIWorm\neuronXcore\rtn" -I"G:\braingo\BAAIWorm\neuronXcore" -I"G:\braingo\BAAIWorm\owl\owl\include" -I"G:\braingo\BAAIWorm\owl\owl\common" -I"C:\ProgramData\NVIDIA Corporation\OptiX SDK 9.1.0\include" "G:\braingo\BAAIWorm\neuronXcore\rtn\device\basicNeurons.cu" -o "G:\braingo\BAAIWorm\build\basicNeurons.ptx"
echo EXIT_CODE=%ERRORLEVEL%
