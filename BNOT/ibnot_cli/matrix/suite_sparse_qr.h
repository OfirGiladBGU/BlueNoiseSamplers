#ifndef _SUITESPARSEQR_WRAPPER_H
#define _SUITESPARSEQR_WRAPPER_H 1

// Sparse QR solvers for the Newton step on the weights (Scene::solve_linear_system).
// Which one runs is chosen at run time with --sparse-solver (see sparse_solver.h).
//
//   SuiteSparseQRFactorizer   "suitesparse_qr", the default. SuiteSparseQR (SPQR), the solver library
//                             of the original BNOT code. Compiled only with IBNOT_WITH_SUITESPARSE.
//   EigenSparseQRFactorizer   "eigen_qr". Eigen::SparseQR, the only solver of earlier versions of this
//                             port. On this matrix it behaves like a dense factorization (time grows
//                             roughly cubically with the number of sites), so it is far slower beyond
//                             about 2000 sites.
//
// Both return the BASIC solution of the (singular) weight system, x = E * (R \ (Q' b)), so they give
// the same Newton step and the same point sets up to rounding. The original BNOT wrapper returns the
// MINIMUM-NORM solution instead; with it the Newton iteration can stall on images with large empty
// regions, where the weight Laplacian is nearly singular, so it is not used here.

// STL
#include <cmath>
#include <vector>

// Eigen
#include <Eigen/SparseCore>
#include <Eigen/SparseQR>
#include <Eigen/OrderingMethods>

// local
#include "sparse_matrix.h"

//
// Class EigenSparseQRFactorizer
//
class EigenSparseQRFactorizer {
private:
    typedef Eigen::SparseMatrix<double, Eigen::ColMajor, int> EigenSparseMatrix;
    typedef Eigen::Triplet<double, int> EigenTriplet;
    typedef Eigen::SparseQR<EigenSparseMatrix, Eigen::COLAMDOrdering<int> > EigenSolver;

    EigenSparseMatrix m_matrix;
    EigenSolver m_solver;
    bool m_ready;

public:
    EigenSparseQRFactorizer()
    {
        m_ready = false;
    }

    bool factorize(const SparseMatrix& A)
    {
        m_matrix = convert_to_eigen_sparse(A);
        m_solver.compute(m_matrix);
        m_ready = (m_solver.info() == Eigen::Success);
        return m_ready;
    }

    bool solve(const std::vector<double>& rhs, std::vector<double>& x)
    {
        if (!m_ready) return false;

        Eigen::VectorXd b = Eigen::VectorXd::Zero(rhs.size());
        for (unsigned i = 0; i < rhs.size(); ++i) b[static_cast<int>(i)] = rhs[i];

        Eigen::VectorXd solution = m_solver.solve(b);
        if (m_solver.info() != Eigen::Success) return false;

        x.resize(solution.size());
        for (int i = 0; i < solution.size(); ++i)
        {
            if (!std::isfinite(solution[i])) return false;
            x[static_cast<unsigned>(i)] = solution[i];
        }
        return true;
    }

private:
    EigenSparseMatrix convert_to_eigen_sparse(const SparseMatrix& A) const
    {
        std::vector<EigenTriplet> triplets;
        triplets.reserve(A.numNonZeros());

        for (unsigned i = 0; i < A.numRows(); ++i)
        {
            SparseArray row = A.getRow(i);
            for (unsigned j = 0; j < row.numNonZeros(); ++j)
            {
                triplets.push_back(EigenTriplet(static_cast<int>(i),
                                                static_cast<int>(row.readIndex(j)),
                                                row.readValue(j)));
            }
        }

        EigenSparseMatrix matrix(static_cast<int>(A.numRows()),
                                 static_cast<int>(A.numColumns()));
        matrix.setFromTriplets(triplets.begin(), triplets.end());
        matrix.makeCompressed();
        return matrix;
    }
};

#if defined(IBNOT_WITH_SUITESPARSE)

// SuiteSparseQR
#include <SuiteSparseQR.hpp>
#include <cholmod.h>

//
// Class SuiteSparseQRFactorizer
//
class SuiteSparseQRFactorizer {
private:
    cholmod_common _common;
    SuiteSparseQR_factorization<double>* _QR;

public:
    SuiteSparseQRFactorizer()
    {
        cholmod_l_start(&_common);
        _QR = NULL;
    }

    ~SuiteSparseQRFactorizer()
    {
        if (_QR) SuiteSparseQR_free<double>(&_QR, &_common);
        cholmod_l_finish(&_common);
    }

    bool factorize(const SparseMatrix& A)
    {
        if (_QR) return false;
        cholmod_sparse* At = convert_transpose_to_cholmod_sparse(A);
        _QR = SuiteSparseQR_factorize<double>(SPQR_ORDERING_DEFAULT, SPQR_DEFAULT_TOL, At, &_common);
        cholmod_l_free_sparse(&At, &_common);
        return _QR != NULL;
    }

    bool solve(const std::vector<double>& rhs, std::vector<double>& x)
    {
        if (!_QR) return false;

        // Basic solution, x = E * (R \ (Q' b)), with zeros for the columns the factorization found
        // dependent: what Eigen::SparseQR::solve returns. The weight Laplacian is symmetric, so the
        // factorization of its transpose made in factorize() is the factorization of A itself.
        cholmod_dense* b = convert_to_cholmod_dense(rhs);
        cholmod_dense* y = SuiteSparseQR_qmult(SPQR_QTX, _QR, b, &_common);
        cholmod_l_free_dense(&b, &_common);
        if (!y) return false;

        cholmod_dense* z = SuiteSparseQR_solve(SPQR_RETX_EQUALS_B, _QR, y, &_common);
        cholmod_l_free_dense(&y, &_common);
        if (!z) return false;

        convert_to_array(z, x);
        cholmod_l_free_dense(&z, &_common);
        return true;
    }

private:
    cholmod_sparse* convert_transpose_to_cholmod_sparse(const SparseMatrix& A)
    {
        // B = A'
        long* colptr;
        long* index;
        double* value;
        int nnz = (int) A.copyCRS(colptr, index, value);
        cholmod_sparse* B = cholmod_l_allocate_sparse(A.numColumns(), A.numRows(), nnz,
                                                      1, 1, 0, CHOLMOD_REAL, &_common);
        B->p = (void*) colptr;
        B->i = (void*) index;
        B->x = (void*) value;
        return B;
    }

    cholmod_dense* convert_to_cholmod_dense(const std::vector<double>& a)
    {
        cholmod_dense* b = cholmod_l_allocate_dense(a.size(), 1, a.size(), CHOLMOD_REAL, &_common);
        double* tmp = (double*) b->x;
        for (unsigned i = 0; i < a.size(); ++i) tmp[i] = a[i];
        return b;
    }

    void convert_to_array(cholmod_dense* a, std::vector<double>& b)
    {
        b.resize(a->nrow);
        double* tmp = (double*) a->x;
        for (unsigned i = 0; i < a->nrow; ++i) b[i] = tmp[i];
    }
};

#endif  // IBNOT_WITH_SUITESPARSE

#endif
