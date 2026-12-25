// Conditional likelihood and one-step filtering. See docs/vol.md.
// The names and order of the parameters are defined in vol.py::_params.
#include <cmath>
#include <limits>
#include <algorithm>

namespace {
constexpr double bad = std::numeric_limits<double>::infinity();
constexpr double pi = 3.1415926535897932384626433832795;

// Standardized Student distribution, so E[z^2] = 1.
struct Student {
    const double v, k, c, center;
    explicit Student(double nu) :
        v(nu-2.0), k(0.5*(nu+1.0)),
        c(std::lgamma(k)-std::lgamma(0.5*nu)-0.5*std::log(pi*v)),
        center(2.0*v*std::exp(c)/(nu-1.0)) {}
    double logpdf(double r2, double h) const {
        return c-0.5*std::log(h)-k*std::log1p(r2/(v*h));
    }
};

// Parallel variance recursions (Haas et al.) and one-sided Hamilton filter.
double ms(int n, const double* y, const double* p, double* out, const Student& t) {
    double h1=p[1]/(1-p[2]-p[3]), h2=p[4]/(1-p[5]-p[6]);
    double prob=(1-p[8])/(2-p[7]-p[8]), ll=0.;
    for (int i=0; i<n; ++i) {
        if (out) {
            out[3*i]=h1;
            out[3*i+1]=h2;
            out[3*i+2]=prob;
        }
        const double r2=y[i]*y[i];
        const double l1=std::log(prob)+t.logpdf(r2,h1);
        const double l2=std::log1p(-prob)+t.logpdf(r2,h2);
        const double lp=std::max(l1,l2)+std::log1p(std::exp(-std::abs(l1-l2)));
        if (!out) ll+=lp;
        const double filtered=std::exp(l1-lp);
        prob=filtered*p[7]+(1-filtered)*(1-p[8]);
        h1=p[1]+p[2]*r2+p[3]*h1;
        h2=p[4]+p[5]*r2+p[6]*h2;
    }
    return -ll/n;
}
}

extern "C" double vol_filter(int model, int n, const double* y, const double* x,
                             const double* p, double* out, double* meas_sd) {
    const Student t(p[0]);
    if (model==6) return ms(n,y,p,out,t);
    double h=1., f=0., ll=0., sse=0.;
    for (int i=0; i<n; ++i) {
        if (!(h>0. && std::isfinite(h))) return bad;
        if (out) out[3*i]=h;  // Current return has not been read yet.
        const double r=y[i], r2=r*r;
        if (!out) ll+=t.logpdf(r2,h);
        switch (model) {
        case 0:
            h=p[1]+p[2]*r2+p[3]*h;
            break;
        case 2:
            h=p[1]*h+(1-p[1])*(r-p[2])*(r-p[2]);
            break;
        case 3:
            h=p[1]+(p[2]+(r<0 ? p[4] : 0.0))*r2+p[3]*h;
            break;
        case 4: {
            const double z=r/std::sqrt(h);
            f=p[1]+p[2]*(std::abs(z)-t.center)+p[3]*f+p[4]*z;
            h=std::exp(f);
            break;
        }
        case 7: {
            const double score=(p[0]+3)/p[0]*((p[0]+1)*r2/(t.v*h+r2)-1);
            f=p[1]+p[2]*score+p[3]*f;
            h=std::exp(f);
            break;
        }
        case 13: {
            if (!out) {
                const double z=r/std::sqrt(h);
                const double err=x[i]-p[4]-p[5]*f-p[6]*z-p[7]*(z*z-1);
                sse+=err*err;
            }
            f=p[1]+p[2]*f+p[3]*x[i];
            h=std::exp(f);
            break;
        }
        default: return bad;
        }
    }
    if (model==13 && !out) {
        // Profile the standard deviation of the Gaussian measurement error.
        const double sd=std::max(std::sqrt(sse/n),1e-6);
        if (meas_sd) *meas_sd=sd;
        ll-=0.5*(n*std::log(2*pi*sd*sd)+sse/(sd*sd));
    }
    return -ll/n;
}
