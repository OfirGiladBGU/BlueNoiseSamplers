#ifndef _SPARSE_SOLVER_H_
#define _SPARSE_SOLVER_H_ 1

// Which sparse linear solver the Newton step on the weights uses (Scene::solve_linear_system).
// Chosen at run time with --sparse-solver; the two solver classes are in matrix/suite_sparse_qr.h.
//
//   suitesparse_qr   SuiteSparseQR, the solver library of the original BNOT code. Default.
//                    Needs a build with SuiteSparse (CMake option IBNOT_WITH_SUITESPARSE, ON by default).
//   eigen_qr         Eigen::SparseQR. Always available. Same point sets, but far slower beyond
//                    about 2000 sites.

#include <string>

enum
{
    SPARSE_SOLVER_EIGEN_QR = 0,
    SPARSE_SOLVER_SUITESPARSE_QR = 1
};

#if defined(IBNOT_WITH_SUITESPARSE)
#define SPARSE_SOLVER_DEFAULT SPARSE_SOLVER_SUITESPARSE_QR
#else
#define SPARSE_SOLVER_DEFAULT SPARSE_SOLVER_EIGEN_QR
#endif

inline const char* sparse_solver_name(int solver)
{
    return solver == SPARSE_SOLVER_SUITESPARSE_QR ? "suitesparse_qr" : "eigen_qr";
}

// Returns -1 for an unknown name.
inline int sparse_solver_from_name(const std::string& name)
{
    if (name == "suitesparse_qr") return SPARSE_SOLVER_SUITESPARSE_QR;
    if (name == "eigen_qr") return SPARSE_SOLVER_EIGEN_QR;
    return -1;
}

// Is this solver compiled into the binary?
inline bool sparse_solver_available(int solver)
{
#if defined(IBNOT_WITH_SUITESPARSE)
    return solver == SPARSE_SOLVER_SUITESPARSE_QR || solver == SPARSE_SOLVER_EIGEN_QR;
#else
    return solver == SPARSE_SOLVER_EIGEN_QR;
#endif
}

#endif
