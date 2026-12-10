// fp: sparse linear solve, the core of 510.parest's finite-element code. A 3-D Poisson problem
// (7-point stencil, variable coefficients) on a 64^3 grid, assembled as a sparse matrix and solved with
// Eigen's conjugate gradient and incomplete-Cholesky preconditioning, fixed iteration counts.
// Built with EIGEN_DONT_VECTORIZE: vectorization is the compiler's. Checksum: solution bits.
#include "harness.h"
#include <Eigen/Sparse>
#include <Eigen/IterativeLinearSolvers>
#include <vector>

static uint64_t run(const char *in, int scale) {
  (void)in;
  const int N = 64, n = N * N * N;
  auto id = [&](int i, int j, int k) { return (i * N + j) * N + k; };
  h_rng r = {3};
  std::vector<double> kappa(n);
  for (auto &x : kappa) x = 1.0 + 9.0 * h_unit(&r);
  std::vector<Eigen::Triplet<double>> t;
  t.reserve(7 * n);
  for (int i = 0; i < N; i++)
    for (int j = 0; j < N; j++)
      for (int k = 0; k < N; k++) {
        int p = id(i, j, k);
        double diag = 0;
        int nb[6][3] = {{i - 1, j, k}, {i + 1, j, k}, {i, j - 1, k}, {i, j + 1, k}, {i, j, k - 1}, {i, j, k + 1}};
        for (auto &q : nb) {
          double c = kappa[p];
          if (q[0] >= 0 && q[0] < N && q[1] >= 0 && q[1] < N && q[2] >= 0 && q[2] < N) {
            c = 0.5 * (kappa[p] + kappa[id(q[0], q[1], q[2])]);
            t.emplace_back(p, id(q[0], q[1], q[2]), -c);
          }
          diag += c;
        }
        t.emplace_back(p, p, diag);
      }
  Eigen::SparseMatrix<double> A(n, n);
  A.setFromTriplets(t.begin(), t.end());
  Eigen::VectorXd b(n);
  for (int p = 0; p < n; p++) b[p] = h_unit(&r) - 0.5;
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
    Eigen::ConjugateGradient<Eigen::SparseMatrix<double>, Eigen::Lower | Eigen::Upper, Eigen::IncompleteCholesky<double>> ic;
    ic.setMaxIterations(60);
    ic.setTolerance(0);
    ic.compute(A);
    Eigen::VectorXd x = ic.solve(b);
    Eigen::ConjugateGradient<Eigen::SparseMatrix<double>, Eigen::Lower | Eigen::Upper> dg;
    dg.setMaxIterations(250);
    dg.setTolerance(0);
    dg.compute(A);
    Eigen::VectorXd z = dg.solve(b);
    if (rep == 0) ck = h_fnv(h_fnv(ck, x.data(), n * sizeof(double)), z.data(), n * sizeof(double));
  }
  return ck;
}
H_MAIN("eigen_cg")
