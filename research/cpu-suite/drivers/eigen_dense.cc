// fp: dense linear algebra (Eigen): matrix product, LU with partial pivoting and a symmetric eigensolver,
// the kernels of molecular-dynamics and modelling codes (508.namd, 544.nab domain).
// Built with EIGEN_DONT_VECTORIZE: vectorization is the compiler's. Checksum: result bits.
#include "harness.h"
#include <Eigen/Dense>

static uint64_t run(const char *in, int scale) {
  (void)in;
  h_rng r = {9};
  auto fill = [&](Eigen::MatrixXd &m) { for (Eigen::Index i = 0; i < m.size(); i++) m.data()[i] = h_unit(&r) - 0.5; };
  Eigen::MatrixXd a(768, 768), b(768, 768), s(320, 320);
  fill(a); fill(b); fill(s);
  s = (s + s.transpose()).eval();
  Eigen::VectorXd rhs(768);
  for (int i = 0; i < 768; i++) rhs[i] = h_unit(&r);
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
    Eigen::MatrixXd c = a * b;
    Eigen::PartialPivLU<Eigen::MatrixXd> lu(c);
    Eigen::VectorXd x = lu.solve(rhs);
    Eigen::SelfAdjointEigenSolver<Eigen::MatrixXd> es(s);
    if (rep == 0) {
      ck = h_fnv(ck, c.data(), c.size() * sizeof(double));
      ck = h_fnv(ck, x.data(), x.size() * sizeof(double));
      ck = h_fnv(ck, es.eigenvalues().data(), es.eigenvalues().size() * sizeof(double));
    }
  }
  return ck;
}
H_MAIN("eigen_dense")
