cmake_minimum_required(VERSION 3.15)
project(baaiworm_core LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 14)
set(CMAKE_WINDOWS_EXPORT_ALL_SYMBOLS ON)

# MSVC compatibility: M_PI and assert
add_compile_definitions(_USE_MATH_DEFINES)
add_compile_definitions(SOFTCON_DIR="${CMAKE_SOURCE_DIR}")
if(MSVC)
    add_compile_options(/FI"${CMAKE_SOURCE_DIR}/msvc_compat.h")
    add_compile_definitions(BOOST_PYTHON_STATIC_LIB BOOST_NUMPY_STATIC_LIB BOOST_ALL_NO_LIB)
endif()

# Find packages via vcpkg
find_package(Eigen3 REQUIRED)
find_package(Python3 COMPONENTS Development NumPy REQUIRED)
find_package(Boost COMPONENTS filesystem python312 REQUIRED)
find_package(OpenGL REQUIRED)
find_package(GLUT REQUIRED)
find_package(CUDAToolkit REQUIRED)
find_package(glfw3 REQUIRED)
find_package(imgui CONFIG REQUIRED)
find_package(GLEW REQUIRED)

# Pre-built OWL libraries and includes
set(OWL_LIB_DIR "${CMAKE_SOURCE_DIR}/owl/build/Release")
set(OWL_INCLUDE_DIRS
    "${CMAKE_SOURCE_DIR}/owl/owl/include"
    "${CMAKE_SOURCE_DIR}/owl/owl/common"
    "${CMAKE_SOURCE_DIR}/owl/samples/common"
    "C:/ProgramData/NVIDIA Corporation/OptiX SDK 9.1.0/include"
    ${CUDAToolkit_INCLUDE_DIRS}
)

# FEM library
file(GLOB fem_srcs "Metaworm/sim/fem/*.h" "Metaworm/sim/fem/*.cpp"
     "Metaworm/sim/fem/Constraint/*.h" "Metaworm/sim/fem/Constraint/*.cpp"
     "Metaworm/sim/fem/Mesh/*.h" "Metaworm/sim/fem/Mesh/*.cpp")
add_library(fem ${fem_srcs})
target_include_directories(fem PUBLIC 
    ${PROJECT_SOURCE_DIR}/Metaworm/sim/fem)
target_link_libraries(fem PUBLIC Eigen3::Eigen)

# Sim library
file(GLOB sim_srcs "Metaworm/sim/*.h" "Metaworm/sim/*.cpp")
file(GLOB sim_util_srcs "Metaworm/sim/util/*.h" "Metaworm/sim/util/*.cpp" "Metaworm/sim/util/json/*.h" "Metaworm/sim/util/json/*.cpp")
add_library(sim ${sim_srcs} ${sim_util_srcs})
target_include_directories(sim PUBLIC
    ${Python3_INCLUDE_DIRS}
    ${Boost_INCLUDE_DIRS}
    ${PROJECT_SOURCE_DIR}/Metaworm/sim
    ${PROJECT_SOURCE_DIR}/Metaworm/sim/fem)
target_link_libraries(sim Boost::filesystem Boost::python312 Python3::Python Python3::NumPy Eigen3::Eigen fem)

# Render library (GL/GLUT based, no OptiX)
file(GLOB render_srcs "Metaworm/render/*.h" "Metaworm/render/*.cpp")
add_library(render ${render_srcs})
target_include_directories(render PUBLIC
    ${Python3_INCLUDE_DIRS}
    ${Boost_INCLUDE_DIRS}
    ${OPENGL_INCLUDE_DIRS}
    ${GLUT_INCLUDE_DIRS}
    ${PROJECT_SOURCE_DIR}/Metaworm/sim
    ${PROJECT_SOURCE_DIR}/Metaworm/sim/fem
    ${PROJECT_SOURCE_DIR}/Metaworm/render)
target_link_libraries(render OpenGL::GL GLUT::GLUT Boost::filesystem Boost::python312 Python3::Python Python3::NumPy Eigen3::Eigen sim fem)

# neuronXcore host-side library (links pre-built OWL, includes CUDA kernels)
# Pre-generated embedded PTX from CUDA device programs (use build_embedded_ptx.bat to regenerate)
set(neuronXcore_srcs
    "neuronXcore/rtn/viewer.cpp"
    "neuronXcore/rtn/material.cpp"
    "neuronXcore/rtn/TubesUtils.cpp"
    "neuronXcore/rtn/OptixTubes.cpp"
    "neuronXcore/rtn/BasicNeurons.cpp"
    "neuronXcore/rtn/Triangles.cpp"
    "neuronXcore/rtn/profiler.cpp"
    "neuronXcore/rtn/CmdlineParser.cpp"
    "neuronXcore/rtn/CameraTrack.cpp"
    "neuronXcore/rtn/CameraMode.cpp"
    "neuronXcore/rtn/Curve.cpp"
    "neuronXcore/rtn/device/embedded_common_programs.cpp"
    "neuronXcore/rtn/device/embedded_neurons_programs.cpp"
    "C:/vcpkg/buildtrees/imgui/src/v1.92.8-8e9c05eb59.clean/backends/imgui_impl_glfw.cpp"
    "C:/vcpkg/buildtrees/imgui/src/v1.92.8-8e9c05eb59.clean/backends/imgui_impl_opengl2.cpp"
)
add_library(neuronXcore_host STATIC ${neuronXcore_srcs})
target_include_directories(neuronXcore_host PUBLIC
    ${PROJECT_SOURCE_DIR}/neuronXcore
    ${PROJECT_SOURCE_DIR}/neuronXcore/rtn
    ${PROJECT_SOURCE_DIR}/neuronXcore/ext
    ${OWL_INCLUDE_DIRS}
    ${Python3_INCLUDE_DIRS}
    ${Boost_INCLUDE_DIRS}
    ${OPENGL_INCLUDE_DIRS}
    ${GLUT_INCLUDE_DIRS}
    ${GLEW_INCLUDE_DIRS}
    ${PROJECT_SOURCE_DIR}/Metaworm/sim
    ${PROJECT_SOURCE_DIR}/Metaworm/sim/fem
    ${PROJECT_SOURCE_DIR}/Metaworm/render
    ${PROJECT_SOURCE_DIR}/owl/samples/common
    "C:/vcpkg/installed/x64-windows/include"
    "C:/vcpkg/buildtrees/imgui/src/v1.92.8-8e9c05eb59.clean/backends"
)
target_link_libraries(neuronXcore_host PUBLIC
    ${OWL_LIB_DIR}/owl_static.lib
    ${OWL_LIB_DIR}/llowl_static.lib
    ${OWL_LIB_DIR}/owl_viewer.lib
    OpenGL::GL GLUT::GLUT GLEW::GLEW glfw imgui::imgui
    Boost::filesystem Boost::python312 Python3::Python Python3::NumPy
    Eigen3::Eigen sim fem render
    CUDA::cudart
    CUDA::cuda_driver
)

# Boost NumPy sources (compiled inline since vcpkg boost-python doesn't include numpy lib)
set(BOOST_NUMPY_SRC
    "G:/braingo/boost_python_build/src/numpy/dtype.cpp"
    "G:/braingo/boost_python_build/src/numpy/matrix.cpp"
    "G:/braingo/boost_python_build/src/numpy/ndarray.cpp"
    "G:/braingo/boost_python_build/src/numpy/numpy.cpp"
    "G:/braingo/boost_python_build/src/numpy/scalars.cpp"
    "G:/braingo/boost_python_build/src/numpy/ufunc.cpp"
)

# Interact module (Python extension)
file(GLOB interact_srcs "Metaworm/interact/*.h" "Metaworm/interact/*.cpp" "Metaworm/interact/*.hpp")
add_library(interact SHARED ${interact_srcs} ${BOOST_NUMPY_SRC})
target_include_directories(interact PUBLIC
    ${Python3_INCLUDE_DIRS}
    ${Boost_INCLUDE_DIRS}
    ${PROJECT_SOURCE_DIR}/Metaworm/sim
    ${PROJECT_SOURCE_DIR}/Metaworm/sim/fem
    ${PROJECT_SOURCE_DIR}/Metaworm/interact
    ${PROJECT_SOURCE_DIR}/Metaworm/render
    ${PROJECT_SOURCE_DIR}/neuronXcore
    ${OWL_INCLUDE_DIRS}
    "G:/braingo/boost_python_build/src"
    ${Python3_NumPy_INCLUDE_DIRS})
target_link_libraries(interact Boost::filesystem Boost::python312 Python3::Python Python3::NumPy Eigen3::Eigen sim fem render neuronXcore_host)
set_target_properties(interact PROPERTIES PREFIX "")
if(WIN32)
    set_target_properties(interact PROPERTIES SUFFIX ".pyd")
endif()

# Copy data files
file(COPY ${PROJECT_SOURCE_DIR}/Metaworm/args DESTINATION ${CMAKE_BINARY_DIR})
file(COPY ${PROJECT_SOURCE_DIR}/Metaworm/data DESTINATION ${CMAKE_BINARY_DIR})

# neuronXcore executable (C++ main program with GLFW viewer + Python interact)
add_executable(neuronXcore "neuronXcore/rtn/neuronXcore.cpp" ${interact_srcs} ${BOOST_NUMPY_SRC})
target_include_directories(neuronXcore PRIVATE
    ${PROJECT_SOURCE_DIR}/Metaworm/interact
    ${Python3_INCLUDE_DIRS}
    ${Boost_INCLUDE_DIRS}
    ${OWL_INCLUDE_DIRS}
    "G:/braingo/boost_python_build/src"
    ${Python3_NumPy_INCLUDE_DIRS}
)
target_link_libraries(neuronXcore neuronXcore_host Boost::filesystem Boost::python312 Python3::Python Python3::NumPy Eigen3::Eigen sim fem render)
set_target_properties(neuronXcore PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${CMAKE_BINARY_DIR}/Release"
)
