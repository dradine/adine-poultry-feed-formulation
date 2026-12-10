from decimal import Decimal as D
from datetime import date
from adineh_v163.resolver import *
from adineh_v163.farm_context import *
def c(**kw):
 d=dict(nutrient_id='SID_LYS',value=D('1.0'),unit='%',basis='as-fed',profile_class=ProfileClass.BREEDER_COMMERCIAL_TARGET,profile_id='p1',profile_version='1',source_id='s1',source_version='1',source_page='p1',source_status='APPROVED',strain_product_id='ROSS_308',sex_basis='MALE');d.update(kw);return Candidate(**d)
def q(**kw):
 d=dict(nutrient_id='SID_LYS',selected_class=ProfileClass.BREEDER_COMMERCIAL_TARGET,strain_product_id='ROSS_308',sex_basis='MALE',age_day=21,body_weight_g=D('800'),unit='%',basis='as-fed');d.update(kw);return ResolveRequest(**d)
def test_exact_resolve():assert RequirementResolver().resolve(q(),[c()]).status==Status.RESOLVED
def test_proxy_requires_target():
 x=RequirementResolver().resolve(q(strain_product_id='COBB_500',allow_proxy=True),[c(is_proxy=True)]);assert x.status==Status.PROXY_REQUIRES_EXPLICIT_TARGET
def test_proxy_target_explicit():
 x=RequirementResolver().resolve(q(strain_product_id='COBB_500',allow_proxy=True),[c(is_proxy=True,proxy_for_strain_product_id='COBB_500')]);assert x.status==Status.RESOLVED
def test_proxy_requires_permission():
 x=RequirementResolver().resolve(q(strain_product_id='COBB_500'),[c(is_proxy=True,proxy_for_strain_product_id='COBB_500')]);assert x.status==Status.PROXY_REQUIRES_EXPLICIT_TARGET
def test_duplicate_sources_conflict():assert RequirementResolver().resolve(q(),[c(),c(profile_id='p2')]).status==Status.SOURCE_CONFLICT
def test_null_value_blocks():assert RequirementResolver().resolve(q(),[c(value=None)]).status==Status.INSUFFICIENT_DATA
def test_out_of_domain():assert RequirementResolver().resolve(q(age_day=70),[c(age_max_day=56)]).status==Status.OUT_OF_DOMAIN
def test_unapproved_source_blocks():assert RequirementResolver().resolve(q(),[c(source_status='PENDING')]).status==Status.INSUFFICIENT_DATA
def test_flock_snapshot_valid():
 s=FlockSnapshot('F','H','FL','C','ROSS_308','MALE',date(2026,1,1),date(2026,1,2),1000,0,2,1,0,0,997,feed_delivered_kg=10,sample_weights_g=(100,110));assert not validate_flock_snapshot(s)
def test_flock_count_reconciliation():
 s=FlockSnapshot('F','H','FL','C','ROSS_308','MALE',date(2026,1,1),date(2026,1,2),1000,0,2,1,0,0,1000);assert validate_flock_snapshot(s)


def test_proxy_same_strain_still_requires_explicit_permission():
 x=RequirementResolver().resolve(q(),[c(is_proxy=True,proxy_for_strain_product_id='ROSS_308')])
 assert x.status==Status.PROXY_REQUIRES_EXPLICIT_TARGET

def test_invalid_body_weight_rejected():
 x=RequirementResolver().resolve(q(body_weight_g=D('0')),[c()])
 assert x.status==Status.OUT_OF_DOMAIN

def test_boolean_age_rejected():
 x=RequirementResolver().resolve(q(age_day=True),[c()])
 assert x.status==Status.OUT_OF_DOMAIN

def test_flock_boolean_count_rejected():
 s=FlockSnapshot('F','H','FL','C','ROSS_308','MALE',date(2026,1,1),date(2026,1,2),True,0,0,0,0,0,True)
 assert any('non-negative integers' in e for e in validate_flock_snapshot(s))

def test_flock_feed_return_cannot_exceed_delivered():
 s=FlockSnapshot('F','H','FL','C','ROSS_308','MALE',date(2026,1,1),date(2026,1,2),100,0,0,0,0,0,100,feed_delivered_kg=10,feed_returned_kg=11)
 assert any('cannot exceed' in e for e in validate_flock_snapshot(s))


def test_energy_system_mismatch_never_crosses_ame_amen_or_wpsa():
    candidate = c(energy_system="AMEn")
    request = q(energy_system="ME_WPSA")
    result = RequirementResolver().resolve(request, [candidate])
    assert result.status == Status.INSUFFICIENT_DATA


def test_digestibility_system_mismatch_never_promotes_digestible_to_sid():
    candidate = c(aa_system="digestible_unspecified")
    request = q(aa_system="SID")
    result = RequirementResolver().resolve(request, [candidate])
    assert result.status == Status.INSUFFICIENT_DATA


def test_phosphorus_availability_system_mismatch_is_not_silently_normalized():
    candidate = c(phosphorus_system="available_unspecified")
    request = q(phosphorus_system="available_classical")
    result = RequirementResolver().resolve(request, [candidate])
    assert result.status == Status.INSUFFICIENT_DATA


def test_exact_nutrient_system_metadata_is_required_for_resolution():
    candidate = c(energy_system="AMEn", aa_system="digestible_unspecified",
                  phosphorus_system="available_unspecified")
    request = q(energy_system="AMEn", aa_system="digestible_unspecified",
                phosphorus_system="available_unspecified")
    assert RequirementResolver().resolve(request, [candidate]).status == Status.RESOLVED
