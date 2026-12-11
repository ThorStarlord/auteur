/* Living Narrative Atelier — Series and Book context (opt-in, read-only).
   Pure helpers over the Studio's series-context projection. A concept is joined to a Book plan only by
   a reference that Book records to the concept's own node id; nothing is joined by equal wording, and
   the project's Series plan and Directions are never joined to a concept or to each other.
   Nothing here writes, accepts or links anything. */
(function(global){
  'use strict';
  var COLLECTION={function:'Book function',inherited:'Inherited Series condition',engines:'Engine',agents:'Agent',
    choice:'Central choice','choice.options':'Choice option','choice.costs_kept_visible':'Cost kept visible',
    'choice.transformation':'Transformation',local_resolution:'Local resolution',series_consequences:'Consequence for the Series',
    later_possibilities:'Later possibility',assumptions:'Assumption',alternatives:'Alternative',unresolved:'Unresolved',
    open_author_decisions:'Open author decision'};
  // What the Working Book owner says each element's standing is. None of these is a commitment.
  var AUTHORITY={agent_working:'agent working proposal',undecided:'undecided',author_reserved:'reserved for the author',
    not_adopted:'hypothetical, not adopted',not_established:'source not established',withdrawn:'withdrawn'};
  var DEPENDENCY={sets_up:'sets up',pays_off:'pays off',depends_on:'depends on',pressures:'pressures',
    contradicts:'contradicts',transforms:'transforms'};

  function sources(ctx){return ctx&&ctx.sources||{};}
  function books(ctx){var w=sources(ctx).working_books;return w&&w.books||[];}

  // Every recorded reference to one Architecture node, Book by Book, exactly as each Book records it.
  function forNode(ctx,nodeId){
    if(!nodeId)return [];
    var out=[];
    books(ctx).forEach(function(book){
      if(book.state!=='working')return;
      (book.references||[]).forEach(function(ref){if(ref.node_id===nodeId)out.push({book:book,ref:ref});});
    });
    return out;
  }
  function count(ref){return {elements:(ref.elements||[]).length,edges:(ref.edges||[]).length};}
  function plural(n,word,many){return n+' '+(n===1?word:(many||word+'s'));}
  function refSummary(ref){var c=count(ref),parts=[];
    if(c.elements)parts.push(plural(c.elements,'element'));if(c.edges)parts.push(plural(c.edges,'typed edge'));
    return parts.join(' and ')||'a reference';}

  // The Working Book owner's own freshness, said plainly. It compares the Book with the current
  // working Architecture; it is not acceptance and not a judgement of the Book.
  function bookFreshness(book){
    var lines=[];
    if(book.freshness==='ready')lines.push({tone:'ok',text:'Written against the current working Architecture.'});
    else{
      if(book.series_changed)lines.push({tone:'warn',text:'Written against an earlier working Architecture request; the Architecture has changed since.'});
      if(book.source_changed)lines.push({tone:'warn',text:'Its Book source items in the canvas changed after it was written.'});
    }
    if(book.semantic_impact==='suspect')lines.push({tone:'warn',text:'Some concepts it refers to were reworded or changed after it was written.'});
    if(book.semantic_impact==='contradictory')lines.push({tone:'bad',text:'A concept it refers to is no longer in the working Architecture.'});
    // Question references are reported apart from node freshness: a changed question never makes the whole Book wrong.
    (book.question_references||[]).forEach(function(q){
      if(q.state==='reworded'||q.state==='moved_and_reworded')lines.push({tone:'warn',text:'A recorded decision refers to an earlier formulation of an open question. It may warrant reconsideration.'});
      else if(q.state==='moved')lines.push({tone:'warn',text:'A recorded decision refers to an open question that now sits at another position, with the same wording.'});
      else if(q.state==='removed')lines.push({tone:'warn',text:'A recorded decision refers to an open question that is no longer open in the Architecture. Removing it is not an answer.'});
      else if(q.state==='version_unavailable'||q.state==='binding_mismatch')lines.push({tone:'bad',text:'The open question a decision refers to cannot be read against the Architecture version it was written against.'});
    });
    return lines;
  }
  function refStanding(ref){
    if(!ref.present)return {tone:'bad',text:'No longer in the working Architecture.'};
    if(ref.changed_since_book)return {tone:'warn',text:'This concept changed after the Book was written.'};
    if(ref.changed_since_book===false)return {tone:'ok',text:'This concept is unchanged in the Architecture since the Book was written.'};
    return null;
  }

  // The Book Direction owner records which Series Direction revision it was accepted against.
  function directionBookFreshness(book){
    if(book.freshness==='current')return {tone:'ok',text:'Accepted against the current Series Direction (revision '+book.current_series_revision+').'};
    if(book.freshness==='series_direction_revised')return {tone:'warn',
      text:'Accepted against Series Direction revision '+book.accepted_against_series_revision+'; the Series Direction is now revision '+
        book.current_series_revision+'. Whether it needs review is for its owner to decide.'};
    return {tone:'warn',text:'Accepted against Series Direction revision '+book.accepted_against_series_revision+
      '; the current Series Direction does not verify, so whether this is current cannot be told.'};
  }

  // An accepted outcome is shown against the exact Book Direction revision it records.
  function outcomeFreshness(outcome){
    if(outcome.freshness==='current')return {tone:'ok',text:'Accepted against the current Book '+outcome.book_number+
      ' Direction (revision '+outcome.current_book_direction_revision+').'};
    if(outcome.freshness==='book_direction_revised')return {tone:'warn',
      text:'Accepted against Book '+outcome.book_number+' Direction revision '+
        (outcome.accepted_against_book_direction&&outcome.accepted_against_book_direction.revision)+
        '; the Book Direction is now revision '+outcome.current_book_direction_revision+'. Whether it needs review is for its owner to decide.'};
    return {tone:'warn',text:'The Book Direction this outcome was accepted against cannot be verified as current.'};
  }

  // What the project keeps, owner by owner, for a one-line orientation. Counts only; no linking.
  function projectSummary(ctx){
    var s=sources(ctx),out=[];
    var plan=s.series_plan,dir=s.series_direction;
    if(plan&&plan.state==='available')out.push({owner:'series_plan',tone:'ok',text:'Series plan “'+plan.title+'” · '+
      plural(plan.books.length,'Book plan')+', '+plural(plan.setups.length,'setup')+', '+plural(plan.payoffs.length,'payoff')+
      ' · author-declared, '+plan.path});
    else if(plan&&(plan.state==='invalid'||plan.state==='unreadable'))out.push({owner:'series_plan',tone:'bad',text:plan.path+' could not be read as a Series plan.'});
    if(dir&&dir.state!=='absent'){
      var ser=dir.series||{},acc=(dir.books||[]).filter(function(b){return b.state==='accepted';}).length;
      var parts=[];
      if(ser.state==='accepted')parts.push('Series Direction “'+ser.title+'” accepted, revision '+ser.revision);
      else if(ser.state==='unverified')parts.push('a Series Direction that no longer matches its acceptance record');
      if(acc)parts.push(plural(acc,'accepted Book Direction'));
      if(dir.state==='unreadable')parts.push('Series journey records that could not be read');
      out.push({owner:'series_direction',tone:ser.state==='unverified'?'bad':'ok',text:parts.join(' · ')||'Series journey records'});
    }
    var outcomes=s.series_outcomes;
    if(outcomes&&outcomes.state==='available'){
      var n=(outcomes.outcomes||[]).filter(function(item){return item.state==='accepted';}).length;
      if(n)out.push({owner:'series_outcomes',tone:'ok',text:plural(n,'accepted Book outcome')});
    }else if(outcomes&&outcomes.state==='unreadable'){
      out.push({owner:'series_outcomes',tone:'bad',text:'Accepted Book outcomes could not be read.'});
    }
    var proposals=s.series_outcome_proposals;
    if(proposals&&proposals.state==='available'){
      var pending=(proposals.proposals||[]).filter(function(item){return item.state==='proposal_noncanonical';}).length;
      if(pending)out.push({owner:'series_outcome_proposals',tone:'warn',text:plural(pending,'unaccepted Book outcome proposal')});
    }
    return out;
  }
  function workingBooks(ctx){return books(ctx).filter(function(b){return b.state==='working';});}
  // A Book (or the whole Book source) that could not be read is reported: it may hold a reference.
  function unreadableBooks(ctx){
    var w=sources(ctx).working_books;
    if(w&&w.state==='unreadable')return ['The working Book architectures could not be read, so whether one records this concept cannot be told.'];
    return books(ctx).filter(function(b){return b.state!=='working';}).map(function(b){
      return 'Book '+b.book_number+'’s working architecture could not be read, so whether it records this concept cannot be told.';});
  }
  // Proposal files the Series journey keeps; which one is behind an accepted record is known only when it verifies.
  function proposalNote(dir){
    var files=dir.proposal_files||{},total=(files.series_direction||0)+(files.book_direction||0);
    var other=dir.other_proposals||{},n=(other.series_direction||0)+(other.book_direction||0);
    var accepted=(dir.series&&dir.series.state==='accepted')||(dir.books||[]).some(function(b){return b.state==='accepted';});
    if(!total)return 'The Series journey keeps no proposal files.';
    if(!accepted)return 'The Series journey keeps '+plural(total,'proposal file')+' and no accepted record. Proposals are not plans, and they are not shown.';
    if(!dir.proposals_accounted)return 'The Series journey keeps '+plural(total,'proposal file')+'. A record here does not verify, so which proposal is behind it cannot be told. Proposals are not shown.';
    return n?'The Series journey also keeps '+plural(n,'proposal file')+' besides those behind the accepted records shown here. They are earlier or were never accepted, and they are not shown.':
      'Each proposal file the Series journey keeps is behind an accepted record shown here.';
  }

  // Plain words for a hypothesis the author may ask the coding agent to investigate. It names the source
  // so the agent can read it; it asserts no link.
  function hypothesisDraft(conceptTitle,recordLabel,source){
    return 'Investigate as a hypothesis, not a recorded link: does “'+conceptTitle+'” relate to '+recordLabel+
      ' ('+source.path+(source.ref?' · '+source.ref:'')+')? Read that source directly. Nothing in either records a link, '+
      'so describe any connection as a possibility for me to judge, and change nothing.';
  }
  function shortHash(h){if(!h)return '';var t=String(h).replace(/^sha256:/,'');return 'sha256:'+t.slice(0,10);}
  function sourceLine(src){
    if(!src)return '';
    var parts=[src.path+(src.ref?' · '+src.ref:'')];
    if(src.revision!==null&&src.revision!==undefined)parts.push('revision '+src.revision);
    if(src.content_hash)parts.push(shortHash(src.content_hash));
    return parts.join(' · ');
  }
  function expressionSource(ctx,bookNumber){
    var rows=sources(ctx).book_expression_sources;
    return rows&&(rows.books||[]).find(function(item){return item.book_number===bookNumber;})||null;
  }
  function outcomeProposals(ctx,bookNumber){
    var source=sources(ctx).series_outcome_proposals;
    return source&&(source.proposals||[]).filter(function(item){
      return item.candidate&&item.candidate.book_number===bookNumber;
    })||[];
  }

  global.AuteurAtelierSeries={forNode:forNode,count:count,refSummary:refSummary,bookFreshness:bookFreshness,refStanding:refStanding,
    directionBookFreshness:directionBookFreshness,outcomeFreshness:outcomeFreshness,projectSummary:projectSummary,workingBooks:workingBooks,
    hypothesisDraft:hypothesisDraft,unreadableBooks:unreadableBooks,proposalNote:proposalNote,sourceLine:sourceLine,
    expressionSource:expressionSource,outcomeProposals:outcomeProposals,shortHash:shortHash,plural:plural,
    COLLECTION:COLLECTION,AUTHORITY:AUTHORITY,DEPENDENCY:DEPENDENCY};
})(window);
