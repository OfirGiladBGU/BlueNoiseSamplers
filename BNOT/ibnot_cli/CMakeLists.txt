cmake_minimum_required(VERSION 3.18)

project(ibnot_new_cli LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Optimized by default: an empty build type leaves the CGAL and Eigen assertions on.
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

# Linear solver of the weight Newton step, chosen at run time with --sparse-solver:
#   suitesparse_qr   SuiteSparseQR, the solver library of the original BNOT code (default; fast)
#   eigen_qr         Eigen::SparseQR (always available; far slower beyond about 2000 sites)
# With IBNOT_WITH_SUITESPARSE=OFF the binary needs no SuiteSparse and offers only eigen_qr.
option(IBNOT_WITH_SUITESPARSE "Build the suitesparse_qr solver (needs SuiteSparse: SPQR, CHOLMOD)" ON)

find_package(CGAL REQUIRED)
find_package(Eigen3 REQUIRED NO_MODULE)

add_executable(ibnot_new_cli
    matrix/sparse_array.cpp
    matrix/sparse_matrix.cpp
    assign.cpp
    energy.cpp
    histogram.cpp
    init.cpp
    io.cpp
    main_cli.cpp
    optimizer.cpp
    regularity.cpp
    sites.cpp
)

target_include_directories(ibnot_new_cli PRIVATE .)
target_link_libraries(ibnot_new_cli PRIVATE CGAL::CGAL Eigen3::Eigen)

if(IBNOT_WITH_SUITESPARSE)
    find_path(SUITESPARSE_INCLUDE_DIR SuiteSparseQR.hpp PATH_SUFFIXES suitesparse)
    find_library(SPQR_LIBRARY spqr)
    find_library(CHOLMOD_LIBRARY cholmod)
    find_library(SUITESPARSECONFIG_LIBRARY suitesparseconfig)
    if(NOT SUITESPARSE_INCLUDE_DIR OR NOT SPQR_LIBRARY OR NOT CHOLMOD_LIBRARY OR NOT SUITESPARSECONFIG_LIBRARY)
        message(FATAL_ERROR
            "SuiteSparse (SPQR, CHOLMOD) was not found. Install it (it is listed in environment.yml), "
            "or configure with -DIBNOT_WITH_SUITESPARSE=OFF to build with the slower eigen_qr solver only.")
    endif()
    target_compile_definitions(ibnot_new_cli PRIVATE IBNOT_WITH_SUITESPARSE)
    target_include_directories(ibnot_new_cli PRIVATE ${SUITESPARSE_INCLUDE_DIR})
    target_link_libraries(ibnot_new_cli PRIVATE ${SPQR_LIBRARY} ${CHOLMOD_LIBRARY} ${SUITESPARSECONFIG_LIBRARY})
endif()
