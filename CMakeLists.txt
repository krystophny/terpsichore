cmake_minimum_required(VERSION 3.20)
project(terpsichore LANGUAGES Fortran)

if(NOT CMAKE_Fortran_COMPILER_ID STREQUAL "GNU")
  message(FATAL_ERROR "TERPSICHORE currently requires GNU Fortran")
endif()

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

option(TERPSICHORE_ENABLE_OPENMP "Enable OpenMP matrix assembly" ON)
if(TERPSICHORE_ENABLE_OPENMP)
  find_package(OpenMP REQUIRED COMPONENTS Fortran)
endif()

add_executable(tpr_ap
  srcs/tpr_modules_ap.f
  srcs/materp_ap.f
  srcs/tprgl0_block_ap.f
  srcs/tprgl1_block_ap.f
  srcs/tprgl2_block_ap.f
  srcs/tprgl3_block_ap.f
  srcs/tprgl5_block_ap.f
  srcs/pamera_block_24.f
  srcs/mtasks_ap.f
  srcs/functions90_it.f
  srcs/blas3rf90.f
)
target_compile_options(tpr_ap PRIVATE
  -fdefault-real-8
  -fallow-argument-mismatch
  -fbacktrace
  -fbounds-check
  -Warray-temporaries
)
if(TERPSICHORE_ENABLE_OPENMP)
  target_link_libraries(tpr_ap PRIVATE OpenMP::OpenMP_Fortran)
endif()

add_executable(vmecv92terps srcs/vmecv92terps.f90)
target_compile_options(vmecv92terps PRIVATE
  -fbacktrace
  -Warray-temporaries
  $<$<CONFIG:Debug>:-fcheck=all>
)

include(CTest)
if(BUILD_TESTING)
  find_package(Python3 REQUIRED COMPONENTS Interpreter)
  add_test(
    NAME equilibrium_input
    COMMAND ${Python3_EXECUTABLE}
            ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_equilibrium_input.py
            $<TARGET_FILE:tpr_ap>
  )
  set_tests_properties(equilibrium_input PROPERTIES TIMEOUT 120)
  add_test(
    NAME stability_safety_controls
    COMMAND ${Python3_EXECUTABLE}
            ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_safety_controls.py
            $<TARGET_FILE:tpr_ap>
  )
  set_tests_properties(stability_safety_controls PROPERTIES TIMEOUT 60)
  add_test(
    NAME vmecv92terps_input
    COMMAND ${Python3_EXECUTABLE}
            ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_vmecv92terps.py
            $<TARGET_FILE:vmecv92terps>
  )
  set_tests_properties(vmecv92terps_input PROPERTIES TIMEOUT 30)
  add_test(
    NAME geometric_current_reconstruction
    COMMAND ${Python3_EXECUTABLE}
            ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_geometric_current.py
            $<TARGET_FILE:tpr_ap>
  )
  set_tests_properties(geometric_current_reconstruction PROPERTIES TIMEOUT 120)
  add_test(
    NAME physical_kinetic_energy
    COMMAND ${Python3_EXECUTABLE}
            ${CMAKE_CURRENT_SOURCE_DIR}/tests/test_physical_kinetic_energy.py
            $<TARGET_FILE:tpr_ap>
  )
  set_tests_properties(physical_kinetic_energy PROPERTIES TIMEOUT 300)
endif()
