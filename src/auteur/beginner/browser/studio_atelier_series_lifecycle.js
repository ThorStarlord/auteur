/* Guided Book-to-Series actions. Proposals and acceptance still belong to the Series owner. */
(function(global){
  'use strict';
  function el(tag,cls,text){var node=document.createElement(tag);if(cls)node.className=cls;if(text!==undefined)node.textContent=text;return node;}
  function button(parent,label,fn,key){var node=el('button','atl-action',label);node.type='button';if(key)node.dataset.key=key;node.addEventListener('click',fn);parent.append(node);return node;}
  function sourceText(source){
    if(!source)return '';
    var parts=[source.expression_id,'revision '+source.revision,'acceptance '+source.acceptance_id,source.content_hash];
    if(source.source_receipt_id)parts.push('Series receipt '+source.source_receipt_id);
    return parts.join(' · ');
  }
  function sourceBlock(parent,source,label){
    if(!source)return;
    var p=el('p','atl-provenance');p.append(el('strong','',label+' · '),document.createTextNode(sourceText(source)));parent.append(p);
  }
  function status(parent,message,tone){parent.append(el('p','atl-note'+(tone?' atl-tone-'+tone:''),message));}
  function pendingSource(context,number){return global.AuteurAtelierSeries.expressionSource(context,number);}
  function transitions(context,number){return global.AuteurAtelierSeries.outcomeProposals(context,number);}
  function renderProposalDiagnostics(parent,proposals){
    if(!proposals)return;
    if(proposals.state==='unreadable')status(parent,'Some stored outcome proposals could not be read.','bad');
    (proposals.proposals||[]).filter(function(item){return item.state==='unavailable';}).forEach(function(item){
      var diagnostic=el('details','atl-series-record atl-series-unavailable-proposal');
      diagnostic.append(el('summary','','Proposal '+(item.candidate_id||'(unknown ID)')+' could not be read'));
      status(diagnostic,item.reason||'The stored proposal is unavailable; no content is shown.','bad');
      parent.append(diagnostic);
    });
  }
  function renderTransitionRows(root){
    var list=el('div','atl-series-transition-rows');
    function addRow(){
      var row=el('fieldset','atl-series-transition');row.append(el('legend','',list.children.length?'Another changed state':'Changed state'));
      var subject=el('input','atl-series-field');subject.type='text';subject.maxLength=240;subject.setAttribute('aria-label','Who or what changed?');
      var attribute=el('input','atl-series-field');attribute.type='text';attribute.maxLength=240;attribute.setAttribute('aria-label','What changed?');
      var before=el('input','atl-series-field');before.type='text';before.maxLength=1000;before.setAttribute('aria-label','Previous value, if any');
      var after=el('input','atl-series-field');after.type='text';after.maxLength=1000;after.setAttribute('aria-label','New value');
      var explanation=el('textarea','atl-series-field');explanation.rows=2;explanation.maxLength=1200;explanation.setAttribute('aria-label','Why this change matters');
      [[subject,'Who or what changed?'],[attribute,'What changed?'],[before,'Before (leave blank if there was no previous value)'],
        [after,'After'],[explanation,'Why this change matters']].forEach(function(pair){
          var label=el('label','atl-series-label',pair[1]);label.append(pair[0]);row.append(label);
        });
      if(list.children.length){button(row,'Remove this changed state',function(){row.remove();},'series-outcome-remove');}
      list.append(row);
    }
    addRow();root.append(list);
    button(root,'Add another changed state',addRow,'series-outcome-add-transition');
    return function(){
      return Array.prototype.map.call(list.querySelectorAll('.atl-series-transition'),function(row,index){
        var fields=row.querySelectorAll('.atl-series-field');
        return {transition_id:'studio-transition-'+(index+1),subject:fields[0].value.trim(),attribute:fields[1].value.trim(),
          before:fields[2].value.trim()||null,after:fields[3].value.trim(),explanation:fields[4].value.trim()};
      });
    };
  }
  function renderProposal(parent,item,lifecycle,onChanged){
    if(item.state!=='proposal_noncanonical'){
      status(parent,item.reason||'This proposal could not be read; no content is shown.','bad');return;
    }
    var candidate=item.candidate,det=el('details','atl-series-record atl-series-proposal');
    det.append(el('summary','','Unaccepted proposal · '+candidate.candidate_id));
    det.append(el('p','atl-note','This is a proposal, not accepted Series state.'));
    sourceBlock(det,candidate.source_book_expression,'Accepted Book Expression');
    det.append(el('p','atl-series-text',candidate.summary));
    var list=el('ul','atl-series-elements');
    candidate.transitions.forEach(function(change){
      var li=el('li','');li.append(el('span','atl-series-kind',change.subject+' · '+change.attribute));
      li.append(el('span','atl-series-text','Before: '+(change.before||'no previous value recorded')));
      li.append(el('span','atl-series-text','After: '+change.after));li.append(el('span','atl-series-line',change.explanation));list.append(li);
    });
    det.append(el('p','atl-series-kicker','Proposed state changes'),list);
    if(candidate.resolved_commitment_ids&&candidate.resolved_commitment_ids.length)
      det.append(el('p','atl-series-line','Resolves commitments: '+candidate.resolved_commitment_ids.join(', ')));
    if(item.freshness==='current'){
      status(det,'The accepted Book Direction and Book Expression sources still match this proposal. Accepting will record the outcome through the Series owner.');
      var accept=button(det,'Accept this Book '+candidate.book_number+' Series outcome',function(){
        accept.disabled=true;status(det,'Checking the exact sources and Series state…');
        lifecycle.acceptOutcome(candidate.candidate_id).then(function(){onChanged();},function(error){
          accept.disabled=false;status(det,error.message||String(error),'bad');
        });
      },'series-outcome-accept:'+candidate.candidate_id);
      accept.classList.add('atl-action-primary');
    }else{
      status(det,'The accepted source has changed or cannot be verified. This owner will not accept the proposal.','warn');
    }
    parent.append(det);
  }
  function renderBook(parent,context,book,lifecycle,onChanged){
    var number=book.book_number,section=el('details','atl-series-record atl-series-lifecycle-book');
    section.dataset.key='series-lifecycle-book:'+number;
    section.append(el('summary','','Book '+number+' · '+book.title));
    sourceBlock(section,book.source,'Accepted Book Direction');
    var source=pendingSource(context,number);
    if(book.freshness!=='current'){
      status(section,'This Book Direction is not current against the accepted Series Direction. Review it through the Series owner before connecting a Book.','warn');
    }else if(!source||source.state!=='current'){
      var form=el('div','atl-series-source-form');
      status(form,'Connect the current accepted Book Expression. Auteur records a reference; it does not copy or change the Book.');
      var path=el('input','atl-series-field');path.type='text';path.autocomplete='off';path.placeholder='Leave blank when the accepted Book is in this project';path.setAttribute('aria-label','Separate Book project folder');
      var label=el('label','atl-series-label','Separate Book project folder (optional)');label.append(path);form.append(label);
      if(source&&source.state==='unavailable')status(form,source.reason||'The current Book Expression source could not be read.','warn');
      var connect=button(form,'Connect accepted Book '+number,function(){
        connect.disabled=true;status(form,'Checking Book acceptance and Series Direction…');
        lifecycle.importBookSource(number,path.value.trim()).then(function(){onChanged();},function(error){
          connect.disabled=false;status(form,error.message||String(error),'bad');
        });
      },'series-book-source-import:'+number);
      connect.classList.add('atl-action-primary');section.append(form);
    }else{
      sourceBlock(section,source.source,'Current accepted Book Expression');
      var proposalRows=transitions(context,number);
      proposalRows.forEach(function(item){renderProposal(section,item,lifecycle,onChanged);});
      var form=el('form','atl-series-outcome-form');form.addEventListener('submit',function(event){
        event.preventDefault();
        var summaryField=form.querySelector('[name="summary"]'),summary=summaryField.value.trim();
        var changes=readRows();
        if(!summary){status(form,'Describe what changed in this Book before preparing an outcome.','bad');return;}
        if(!changes.length||changes.some(function(change){return !change.subject||!change.attribute||!change.after||!change.explanation;})){
          status(form,'Each changed state needs a subject, attribute, after value, and explanation.','bad');return;
        }
        var resolved=Array.prototype.filter.call(form.querySelectorAll('[data-commitment]:checked'),function(x){return x.checked;})
          .map(function(x){return x.getAttribute('data-commitment');});
        var submit=form.querySelector('[type="submit"]');submit.disabled=true;status(form,'Saving a noncanonical proposal through the Series owner…');
        lifecycle.proposeOutcome(number,{summary:summary,transitions:changes,resolved_commitment_ids:resolved})
          .then(function(){onChanged();},function(error){submit.disabled=false;status(form,error.message||String(error),'bad');});
      });
      form.append(el('p','atl-note','Prepare an outcome proposal from the completed Book. It will appear here for review and will not change Series state until you accept it.'));
      var summary=el('textarea','atl-series-field');summary.name='summary';summary.rows=2;summary.maxLength=2000;summary.setAttribute('aria-label','What changed in this Book?');
      var summaryLabel=el('label','atl-series-label','What changed in this Book?');summaryLabel.append(summary);form.append(summaryLabel);
      var readRows=renderTransitionRows(form);
      var direction=context.sources.series_direction,acceptedSeries=direction&&direction.series;
      var commitments=acceptedSeries&&acceptedSeries.state==='accepted'?acceptedSeries.commitments||[]:[];
      if(commitments.length){
        form.append(el('p','atl-series-kicker','Series commitments resolved by this Book (optional)'));
        commitments.forEach(function(commitment){
          var check=el('input','');check.type='checkbox';check.setAttribute('data-commitment',commitment.commitment_id);
          var label=el('label','atl-series-label atl-series-commitment',commitment.commitment_id+' · '+commitment.statement);label.prepend(check);form.append(label);
        });
      }
      var submit=el('button','atl-action atl-action-primary','Save unaccepted Book outcome proposal');submit.type='submit';form.append(submit);
      section.append(form);
    }
    parent.append(section);
  }
  function render(container,context,lifecycle,onChanged){
    var section=el('section','atl-series-owner atl-series-lifecycle');section.setAttribute('aria-label','Book-to-Series continuation');
    section.append(el('h4','atl-section-title','Continue a completed Book into the Series'));
    section.append(el('p','atl-note','A connected Book source, an unaccepted outcome proposal, and an accepted Series outcome are separate steps. Every step uses its existing owner.'));
    var proposals=context.sources.series_outcome_proposals;
    renderProposalDiagnostics(section,proposals);
    var direction=context.sources.series_direction;
    if(!direction||direction.state==='absent'){
      status(section,'Accept a Series Direction and Book Direction through the Series owner before connecting a completed Book.');
      container.append(section);return;
    }
    if(direction.state==='unreadable'||direction.state==='unverified'){
      status(section,'The accepted Series Directions cannot be verified. No Book-to-Series action is available.','bad');
      container.append(section);return;
    }
    var books=(direction.books||[]).filter(function(book){return book.state==='accepted';});
    if(!books.length){status(section,'Accept a Book Direction through the Series owner before connecting a completed Book.');}
    books.forEach(function(book){renderBook(section,context,book,lifecycle,onChanged);});
    container.append(section);
  }
  global.AuteurAtelierSeriesLifecycle={render:render};
})(window);
