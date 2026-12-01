# Landing page and public pages views
from django.http import Http404
from django.shortcuts import render

BLOG_POSTS = [
    {
        'slug': 'choosing-daily-weekly-monthly-emis',
        'title': 'Choosing Between Daily, Weekly & Monthly EMIs',
        'category': 'Repayment Planning',
        'category_slug': 'repayment',
        'read_time': '4 min read',
        'published_at': 'November 2026',
        'author': 'Jaynovix Credit Desk',
        'summary': 'Matching your repayment schedule to how your shop or business earns keeps monthly cash flow steady and stress-free.',
        'paragraphs': [
            'For retail shops, kirana stores, and local vendors who earn cash every day, setting aside a small daily or weekly installment is often much easier than paying one large sum at the end of the month.',
            'On the other hand, service professionals, workshops, and invoice-based businesses usually prefer monthly EMIs aligned with their billing and salary cycles.',
            'Before finalizing your loan tenure, compare your average weekly cash inflow against the installment amount so repayments never strain your inventory or supplier budget.',
        ],
        'key_takeaways': [
            'Daily & weekly EMIs work best for high-turnover retail and market vendors.',
            'Monthly EMIs suit equipment loans, clinics, and service businesses.',
            'Always keep a 15–20% cash buffer above your scheduled installment.',
        ],
    },
    {
        'slug': 'documents-needed-for-quick-loan-approval',
        'title': 'Documents Needed for Quick Loan Approval',
        'category': 'Checklist',
        'category_slug': 'checklist',
        'read_time': '3 min read',
        'published_at': 'November 2026',
        'author': 'Jaynovix Operations',
        'summary': 'Keep your Aadhaar card, PAN card, active bank passbook, and current address proof ready for smooth verification.',
        'paragraphs': [
            'Most delays in microfinance loan processing happen because of blurred document photos or mismatched address details between ID proofs and current residence.',
            'Preparing clear, readable copies of your core KYC documents upfront allows our field officer and branch team to complete verification in a single cycle.',
            'If a specific document is ever flagged as unclear, Jaynovix allows targeted re-upload of just that file without restarting your entire application.',
        ],
        'key_takeaways': [
            'Identity Proof: Clear Aadhaar Card and PAN Card.',
            'Banking Proof: Active bank passbook or cancelled cheque with IFSC.',
            'Address Proof: Recent electricity bill, water bill, or rental agreement.',
        ],
    },
    {
        'slug': 'why-your-loan-closure-noc-matters',
        'title': 'Why Your Loan Closure NOC Matters',
        'category': 'Loan Closure',
        'category_slug': 'closure',
        'read_time': '3 min read',
        'published_at': 'November 2026',
        'author': 'Jaynovix Customer Care',
        'summary': 'Once your final EMI is paid, collecting your official No Objection Certificate keeps your credit record clean for future loans.',
        'paragraphs': [
            'A No Objection Certificate (NOC) is your formal proof that all principal, interest, and applicable charges on a loan account have been settled in full.',
            'Keeping your signed NOC safely helps you qualify faster for higher-limit business loans in the future and prevents any ambiguity in your financial records.',
            'At Jaynovix, once all scheduled EMIs are cleared, your branch initiates a Loan Close Request and issues your official NOC PDF upon confirmation.',
        ],
        'key_takeaways': [
            'Verify all EMIs and late fees (if any) are marked paid before closure.',
            'Request your official NOC PDF from your branch upon final settlement.',
            'Store the NOC alongside your original disbursement summary.',
        ],
    },
    {
        'slug': 'using-working-capital-before-peak-seasons',
        'title': 'Using Working Capital to Stock Up Before Peak Seasons',
        'category': 'Business Credit',
        'category_slug': 'business',
        'read_time': '5 min read',
        'published_at': 'October 2026',
        'author': 'Jaynovix MSME Advisory',
        'summary': 'How small traders use short-tenure working capital loans to buy bulk inventory at wholesale discounts.',
        'paragraphs': [
            'Festive and harvest seasons bring higher customer demand, but suppliers often require upfront payment for bulk wholesale orders.',
            'A short-term working capital loan helps you lock in better supplier margins, avoid stockouts on fast-moving items, and repay gradually from seasonal sales.',
            'By pairing working capital with a 90-day or 6-month EMI plan, small merchants can grow revenue without draining their emergency cash reserves.',
        ],
        'key_takeaways': [
            'Borrow only what matches confirmed seasonal demand and turnover.',
            'Compare supplier bulk discounts against total loan interest.',
            'Use weekly EMIs to align repayments with peak-season sales.',
        ],
    },
    {
        'slug': 'how-jlg-group-loans-empower-women-entrepreneurs',
        'title': 'How JLG Group Loans Empower Women Entrepreneurs',
        'category': 'Business Credit',
        'category_slug': 'business',
        'read_time': '4 min read',
        'published_at': 'October 2026',
        'author': 'Jaynovix Community Finance',
        'summary': 'Joint Liability Group lending opens doors to formal credit for tailors, food vendors, and home-based businesses.',
        'paragraphs': [
            'Many skilled micro-entrepreneurs lack traditional property collateral, making it difficult to access formal bank credit.',
            'Through Joint Liability Groups (JLGs), 4 to 10 community members support each other’s creditworthiness, unlocking affordable capital for sewing machines, catering supplies, and retail kiosks.',
            'Regular weekly group collections build strong repayment discipline and create a reliable track record for larger individual business loans later.',
        ],
        'key_takeaways': [
            'No physical property collateral required for eligible JLG members.',
            'Simple weekly repayment schedule suited to micro-enterprises.',
            'Builds formal credit history for future business expansion.',
        ],
    },
    {
        'slug': 'what-to-do-during-temporary-cash-crunch',
        'title': 'What to Do If You Face a Temporary Cash Crunch',
        'category': 'Repayment Planning',
        'category_slug': 'repayment',
        'read_time': '4 min read',
        'published_at': 'October 2026',
        'author': 'Jaynovix Credit Desk',
        'summary': 'Communicating early with your branch helps you avoid overdue penalties and explore structured rescheduling.',
        'paragraphs': [
            'Unexpected medical expenses, supply delays, or local market disruptions can temporarily affect business cash flow.',
            'Instead of skipping installments silently, speaking with your branch manager or field officer early helps you understand your options and keep your account in good standing.',
            'For eligible daily and weekly loan accounts after maturity, Jaynovix provides structured rescheduling plans so borrowers can settle remaining balances smoothly.',
        ],
        'key_takeaways': [
            'Inform your branch or field officer as soon as a cash-flow gap arises.',
            'Review remaining principal and late-fee rules transparently.',
            'Check eligibility for structured post-maturity rescheduling.',
        ],
    },
]


def landing_page(request):
    return render(request, 'landing.html', {'featured_posts': BLOG_POSTS[:3]})


def services_page(request):
    return render(request, 'services.html')


def blog_page(request):
    return render(request, 'blog.html', {'posts': BLOG_POSTS})


def blog_detail(request, slug):
    post = next((p for p in BLOG_POSTS if p['slug'] == slug), None)
    if post is None:
        raise Http404('Article not found')
    related_posts = [p for p in BLOG_POSTS if p['slug'] != slug][:3]
    return render(request, 'blog_detail.html', {
        'post': post,
        'related_posts': related_posts,
    })
