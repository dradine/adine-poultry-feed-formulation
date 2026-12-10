import math,pytest
from adineh_v163.growth import *
def test_bp_positive_and_bounded():
    bp=gompertz_body_protein_kg(30,.8,.04,25);assert 0<bp<.8
def test_bp_asymptote(): assert gompertz_body_protein_kg(1000,.8,.04,25)==pytest.approx(.8)
def test_bp_derivative_units(): assert protein_deposition_g_day(25,.8,.04,25)>0
def test_bp_derivative_finite_difference():
    a=protein_deposition_g_day(25,.8,.04,25);b=finite_difference_deposition_g_day(25,.0001,.8,.04,25);assert a==pytest.approx(b,rel=1e-5)
def test_bp_zero_time_residual_is_reported(): assert math.isfinite(gompertz_bp_initial_residual(.01,.8,.04,25))
def test_allometry_negative_log_intercept_allowed(): assert allometry_y_from_log_intercept(100,-2,.8)>0
def test_bpmax_must_be_positive():
    with pytest.raises(ValueError):gompertz_body_protein_kg(1,0,.1,10)
def test_rate_must_be_positive():
    with pytest.raises(ValueError):gompertz_body_protein_kg(1,1,0,10)
def test_allometry_bp_positive():
    with pytest.raises(ValueError):allometry_y_from_log_intercept(0,-2,.8)
def test_finite_difference_dt_positive():
    with pytest.raises(ValueError):finite_difference_deposition_g_day(1,0,1,.1,2)
