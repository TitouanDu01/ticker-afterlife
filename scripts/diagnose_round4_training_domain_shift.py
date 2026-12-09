"""One exploratory old-benchmark versus known-development name comparison.

No fitting, model loading, score calls, feature selection or fresh/test/private
data access. Uses exactly two declared pair files and the existing stateless
matching.normalize_name implementation, extracted without importing model code.
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
INPUTS={
    'old_benchmark':ROOT/'data/experiments/round4_unseen/pool_historical_stock/input_snapshot/original_pairs.parquet',
    'weak_development':ROOT/'data/experiments/round4_unseen/weak_development.parquet',
}
NORMALIZER=ROOT/'src/ticker_afterlife/matching.py'
JSON_PATH=ROOT/'data/validation/round4/training_domain_shift.json'
REPORT_PATH=ROOT/'docs/ROUND4_TRAINING_DOMAIN_SHIFT.md'
FIGURE_PATH=ROOT/'docs/figures/round4_training_domain_shift.png'
CONTRIBUTION_PATH=ROOT/'docs/research_contributions/round4_training_domain_shift.json'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def normalizer():
    tree=ast.parse(NORMALIZER.read_text(encoding='utf-8'))
    selected=[node for node in tree.body if
        (isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name)
         and node.targets[0].id in {'_NOISE','_NOISE_RE'})
        or (isinstance(node,ast.FunctionDef) and node.name=='normalize_name')]
    if len(selected)!=3:
        raise ValueError('Existing normalizer dependencies changed; review before reproducing')
    namespace={'re':re}
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(NORMALIZER),'exec'),namespace)
    return namespace['normalize_name']

def compare(frame,normalize):
    if frame[['a','b','label']].isna().any().any() or not frame.label.isin([0,1]).all():
        raise ValueError('Expected nonmissing names and existing binary pair labels')
    frame=frame.copy()
    frame['core_a']=frame.a.map(normalize)
    frame['core_b']=frame.b.map(normalize)
    left=frame.core_a.map(lambda name:set(name.split()))
    right=frame.core_b.map(lambda name:set(name.split()))
    frame['core_token_jaccard']=[len(a&b)/len(a|b) if a|b else 0. for a,b in zip(left,right)]
    frame['empty_core_endpoint']=[not a or not b for a,b in zip(left,right)]
    assert frame.core_token_jaccard.between(0,1).all()
    return frame

def class_stats(frame,dataset):
    rows=[]
    for label in (1,0):
        part=frame[frame.label.eq(label)]
        values=part.core_token_jaccard
        rows.append({'dataset':dataset,'label':label,
            'label_description':'Existing same-filer/source-association weak label' if label else 'Existing distinct-filer weak label',
            'pairs':len(part),'mean_jaccard':float(values.mean()),'median_jaccard':float(values.median()),
            'q25_jaccard':float(values.quantile(.25)),'q75_jaccard':float(values.quantile(.75)),
            'zero_overlap_pairs':int(values.eq(0).sum()),'zero_overlap_fraction':float(values.eq(0).mean()),
            'same_core_token_set_pairs':int(values.eq(1).sum()),'same_core_token_set_fraction':float(values.eq(1).mean()),
            'empty_core_endpoint_pairs':int(part.empty_core_endpoint.sum())})
    return rows

def draw(frames,stats):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    figure,axes=plt.subplots(1,2,figsize=(12.8,6.6),sharey=True)
    figure.subplots_adjust(left=.08,right=.98,bottom=.31,top=.80,wspace=.23)
    colors={'old_benchmark':'#2166ac','weak_development':'#d95f02'}
    labels={'old_benchmark':'Old benchmark','weak_development':'Known development'}
    by_key={(r['dataset'],r['label']):r for r in stats}
    for axis,label in zip(axes,(1,0)):
        for dataset,frame in frames.items():
            values=frame.loc[frame.label.eq(label),'core_token_jaccard'].to_numpy()
            points,counts=np.unique(values,return_counts=True)
            x=np.r_[0.,points,1.]
            y=np.r_[0.,np.cumsum(counts)/len(values),1.]
            item=by_key[dataset,label]
            text=(f"{labels[dataset]} (n={len(values):,})\n"
                  f"median {item['median_jaccard']:.2f}; no shared core tokens {item['zero_overlap_fraction']:.2%}")
            axis.step(x,y,where='post',lw=2.5,color=colors[dataset],label=text)
        axis.set_xlim(-.02,1.02);axis.set_ylim(-.02,1.02)
        axis.set_xticks(np.linspace(0,1,6));axis.set_yticks(np.linspace(0,1,6))
        axis.grid(alpha=.18);axis.set_axisbelow(True)
        axis.set_xlabel('Core-token Jaccard overlap\n0 = none; 1 = identical token sets',labelpad=8)
        axis.set_title('Label 1: same-filer/source association' if label else 'Label 0: distinct filers',fontsize=12.5,pad=14)
        axis.legend(loc='upper center',bbox_to_anchor=(.5,-.27),frameon=False,fontsize=9,handlelength=2.3)
    axes[0].set_ylabel('Share of class pairs at or below this overlap',labelpad=10)
    figure.suptitle('Name-overlap shift in the known development sample',fontsize=17,y=.98)
    figure.text(.5,.915,'Exploratory diagnosis after the first test • No fitting, predictions or fresh-holdout access',ha='center',fontsize=10,color='#555555')
    figure.text(.08,.035,'Pair-weighted empirical distributions, not independent-company accuracy. Same existing normalizer for both samples.\n'
                'Old snapshot includes 13 diagnostic negatives excluded from model fitting. Overlap 1 does not prove only cosmetic variation.',fontsize=8.4,color='#555555',va='bottom')
    FIGURE_PATH.parent.mkdir(parents=True,exist_ok=True)
    figure.savefig(FIGURE_PATH,dpi=210,facecolor='white')
    plt.close(figure)

def main():
    input_hashes={name:sha(path) for name,path in INPUTS.items()}
    normalize=normalizer()
    frames={name:compare(pd.read_parquet(path,columns=['a','b','label','kind','cik_a','cik_b']),normalize)
            for name,path in INPUTS.items()}
    stats=[row for name,frame in frames.items() for row in class_stats(frame,name)]
    counts={name:{'all_pairs':len(frame),'positive_pairs':int(frame.label.eq(1).sum()),
                  'negative_pairs':int(frame.label.eq(0).sum()),
                  'endpoint_filers':len(set(frame.cik_a.astype(str))|set(frame.cik_b.astype(str))),
                  'pair_kind_counts':{str(k):int(v) for k,v in frame.kind.value_counts().items()}}
            for name,frame in frames.items()}
    diagnostics=int(frames['old_benchmark'].kind.eq('hard_same_ticker').sum())
    assert counts['old_benchmark']['all_pairs']==20604 and diagnostics==13
    assert counts['weak_development']['all_pairs']==444
    examples=[]
    for name,frame in frames.items():
        # Fixed row-order illustrations of overlap below1; no error/score search.
        chosen=frame[frame.label.eq(1)&frame.core_token_jaccard.lt(1)].head(2)
        for row in chosen.itertuples(index=False):
            examples.append({'dataset':name,'a':row.a,'b':row.b,'label':int(row.label),
                             'core_a':row.core_a,'core_b':row.core_b,'core_token_jaccard':float(row.core_token_jaccard)})
    draw(frames,stats)
    assert input_hashes=={name:sha(path) for name,path in INPUTS.items()}
    result={'generated_at_utc':datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'status':'exploratory_diagnosis_after_first_test',
        'comparison':'One comparison: all frozen old benchmark pairs versus known weak-development pairs, conditional on existing label.',
        'method':{'normalizer':'Existing ticker_afterlife.matching.normalize_name, identical for both datasets; exact function and noise-regex assignments loaded statelessly without model imports.',
                  'normalizer_source_sha256':sha(NORMALIZER),
                  'formula':'J(A,B)=|set(normalize_name(a).split()) intersection set(normalize_name(b).split())| / |their union|',
                  'empty_union_convention':0,'zero_overlap_definition':'No shared retained core token; includes empty-core endpoints, counted separately.',
                  'weighting':'Each stored pair has equal weight within its existing label; no reweighting, learned vocabulary, threshold search or significance test.'},
        'inputs':{name:{'path':path.relative_to(ROOT).as_posix(),'sha256':input_hashes[name]} for name,path in INPUTS.items()},
        'counts':counts,'old_snapshot_diagnostic_pairs_excluded_from_every_model_fit':diagnostics,
        'old_fit_eligible_pair_count':len(frames['old_benchmark'])-diagnostics,
        'class_statistics':stats,'illustration_selection':'First two label-positive pairs with Jaccard<1 in each frozen file row order. Examples are not representative samples or primary legal-name adjudications.',
        'illustrative_existing_label_pairs':examples,
        'controls':{'model_fits':0,'model_score_calls':0,'fresh_or_private_holdout_files_read':False,'candidate_or_features_changed':False,'input_hashes_unchanged':True,'single_comparison_completed':True},
        'limitations':['Descriptive lexical composition, not independent model performance, statistical significance or proof of why any classifier failed.',
          'Existing weak labels and sampling recipes differ: contemporaneous cross-source same-CIK names versus current/former SEC filer names; negative kind proportions differ too.',
          'Set overlap1 does not establish cosmetic-only variation; lower overlap does not establish a legal rename, distinct business or legal identity.',
          'The existing heuristic normalizer removes legal/security/jurisdiction terms and some words; empty-core cases remain explicitly counted.',
          'Pairs can share issuers or aliases, so these are pair-weighted empirical distributions, not independent issuer samples or population estimates.',
          'This diagnosis followed the first test and is not its preregistration, a fresh-test inspection, a new feature/model criterion or causal attribution.'],
        'outputs':{'figure':FIGURE_PATH.relative_to(ROOT).as_posix(),'report':REPORT_PATH.relative_to(ROOT).as_posix()}}
    JSON_PATH.parent.mkdir(parents=True,exist_ok=True)
    JSON_PATH.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    table=pd.DataFrame(stats)
    table['class']=table.label.map({1:'1: same-filer/source',0:'0: distinct-filer'})
    table['zero overlap']=table.zero_overlap_fraction.map(lambda v:f'{v:.2%}')
    table['same token set']=table.same_core_token_set_fraction.map(lambda v:f'{v:.2%}')
    table=table.rename(columns={'dataset':'sample','mean_jaccard':'mean Jaccard','median_jaccard':'median Jaccard','empty_core_endpoint_pairs':'empty-core pairs'})
    by_key={(r['dataset'],r['label']):r for r in stats};op=by_key['old_benchmark',1];np_=by_key['weak_development',1]
    recipe_rows=[{'sample':name,'pair kind':kind,'pairs':n} for name,item in counts.items() for kind,n in item['pair_kind_counts'].items()]
    lines=['# Exploratory name-overlap shift: old benchmark versus known development','',
      f"Generated: {result['generated_at_utc']}. Exploratory diagnosis after the first test; this is not independent performance evidence.",'',
      f"The label-positive median core-token Jaccard is **{op['median_jaccard']:.2f} in the old benchmark versus {np_['median_jaccard']:.2f} in known development**. No-overlap positives are **{op['zero_overlap_pairs']:,}/{op['pairs']:,} ({op['zero_overlap_fraction']:.2%}) versus {np_['zero_overlap_pairs']:,}/{np_['pairs']:,} ({np_['zero_overlap_fraction']:.2%})**. This quantifies different retained wording; it does not prove why a classifier failed or imply every old positive was cosmetic.",'',
      '![Class-specific core-token overlap distributions](figures/round4_training_domain_shift.png)','',
      table[['sample','class','pairs','mean Jaccard','median Jaccard','zero overlap','same token set','empty-core pairs']].round(4).to_markdown(index=False),'',
      'Both samples use the unchanged `matching.normalize_name`: uppercase, replace punctuation and `&`, remove its existing security/legal/jurisdiction noise terms, collapse spaces. Each name becomes a set of retained tokens. Jaccard is intersection size divided by union size; an empty union contributes zero evidence and is counted separately. Curves are empirical cumulative distributions within each label, with equal weight per pair. No model, feature matrix, predictions, vocabulary fitting or threshold selection is involved.','',
      f"The entire requested old snapshot contains {counts['old_benchmark']['all_pairs']:,} pairs, including {diagnostics} diagnostic negatives excluded from every model fit; {len(frames['old_benchmark'])-diagnostics:,} were fit-eligible. The known development input contains {counts['weak_development']['all_pairs']:,} pairs. Pair creation differs:",'',
      pd.DataFrame(recipe_rows).to_markdown(index=False),'',
      'Old positives were constructed from cross-source same-CIK names intended to be contemporaneous; that is not primary proof of synchronized or legally equivalent descriptions. New weak positives associate SEC current/former filer names. Negative near-name sampling also has a different share. These label and sampling differences prevent causal attribution from this single comparison. Pairs may share issuers, so row counts are not independent-company sample sizes.','',
      'The following are the first two existing label-positive pairs with Jaccard below one in each frozen row order. They demonstrate that old positives were not uniformly identical after normalization; they are illustrations, not representative samples or independently verified legal renames.','',
      pd.DataFrame(examples)[['dataset','a','b','label','core_token_jaccard']].round(4).to_markdown(index=False),'',
      'The old illustrations retain preferred-share or debt-security wording. Such text can reduce overlap without a change of business name; the statistic does not distinguish this from a substantive rename.','',
      'Overlap one means the same retained token set, which can still hide substantive differences removed by the heuristic normalizer. Low overlap does not prove a legal rename or distinct ownership. This diagnosis was performed after the first test, accesses no fresh/private holdout, and supplies neither an independent accuracy result nor a new criterion for the fixed candidate. The candidate, model features and tuning remain unchanged.','',
      'Reproduce only this bounded comparison:','',
      '```text','python scripts/diagnose_round4_training_domain_shift.py','```','',
      '[Exact input hashes, class counts and formula](../data/validation/round4/training_domain_shift.json).','']
    REPORT_PATH.write_text('\n'.join(lines),encoding='utf-8')
    contribution={'question':'How does retained name-token overlap differ between the old frozen benchmark and the already known weak-development pairs?',
      'actor':'Codex / bounded post-test domain-composition diagnosis','event_date':'2026-11-14',
      'action':'Compared only the old frozen original_pairs snapshot and known weak_development file, using the identical existing stateless name normalizer and class-specific core-token Jaccard. Reported class/kind counts, zero-overlap and empty-core fractions, deterministic row-order illustrations and pair-weighted ECDFs. No fit, model loading, score calls, fresh/private test access or candidate changes.',
      'outcome':f"Positive-pair median overlap changes from 1.00 to 0.00; mean overlap from {op['mean_jaccard']:.6f} to {np_['mean_jaccard']:.6f}; no-overlap fraction from {op['zero_overlap_fraction']:.2%} to {np_['zero_overlap_fraction']:.2%}. Different negative sampling mixtures are also documented. This is descriptive evidence of lexical composition shift, not proof of error causation or an independent performance result.",
      'status':'verified','evidence':{'counts':counts,'class_statistics':stats,'input_hashes_unchanged':True,'model_fits':0,'model_score_calls':0,'fresh_private_holdout_accessed':False},
      'artifacts':[path.relative_to(ROOT).as_posix() for path in [Path(__file__).resolve(),JSON_PATH,REPORT_PATH,FIGURE_PATH]],
      'limitations':result['limitations'],'next_step':'Integrator may cite the descriptive shift and limitations; stop after this one comparison. Do not change the fixed candidate, feature set or evaluation criterion using this diagnostic.',
      'tags':['round4','post-test-diagnostic','domain-composition','stateless-Jaccard','no-refit','no-fresh-holdout-access']}
    CONTRIBUTION_PATH.write_text(json.dumps(contribution,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'class_statistics':stats,'controls':result['controls'],'json':str(JSON_PATH),'report':str(REPORT_PATH),'figure':str(FIGURE_PATH)},ensure_ascii=True))

if __name__=='__main__':
    main()
