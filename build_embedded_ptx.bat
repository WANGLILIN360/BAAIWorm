@echo off
REM Build embedded PTX from CUDA device programs
REM Usage: build_embedded_ptx.bat <cu_file> <ptx_output> <c_output> <symbol_name>

call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>&1

set CU_FILE=%1
set PTX_OUTPUT=%2
set C_OUTPUT=%3
set SYMBOL=%4

"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.8\bin\nvcc.exe" -ptx -std=c++14 -arch=sm_75 -I"G:\braingo\BAAIWorm\neuronXcore\rtn" -I"G:\braingo\BAAIWorm\neuronXcore" -I"G:\braingo\BAAIWorm\owl\owl\include" -I"G:\braingo\BAAIWorm\owl\owl\common" -I"C:\ProgramData\NVIDIA Corporation\OptiX SDK 9.1.0\include" %CU_FILE% -o %PTX_OUTPUT%
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%

"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.8\bin\bin2c.exe" -c %PTX_OUTPUT% --type char --name %SYMBOL% > %C_OUTPUT%
if %ERRORLEVEL% NEQ 0 exit /b %ERRORLEVEL%
