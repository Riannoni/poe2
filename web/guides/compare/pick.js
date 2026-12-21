const picks=Array.from(document.querySelectorAll('.pick'));
function selectBuild(){
  const target=picks.find(link=>link.hash===location.hash)||picks.find(link=>link.classList.contains('selected'))||picks[0];
  for (const link of picks) {
    const chosen=target===link;
    link.classList.toggle('selected',chosen);
    if(chosen)link.setAttribute('aria-current','location');
    else link.removeAttribute('aria-current');
    document.querySelector(link.hash).hidden=!chosen;
  }
  if(location.hash===target.hash)document.querySelector(target.hash).scrollIntoView({block:'start'});
}
window.addEventListener('hashchange',selectBuild);
selectBuild();
