// Public client config: the Supabase URL and PUBLISHABLE (anon) key. Safe to expose; row level security protects the data.
module.exports = (req, res) => {
  res.setHeader('Cache-Control', 'public, max-age=300');
  res.status(200).json({ url: process.env.SUPABASE_URL || 'https://cwhgjvqnhsbrpobocfwn.supabase.co', key: process.env.SUPABASE_ANON_KEY || 'sb_publishable_dy0HHyPedMXJxDD9DtLYTA_3wEQOQ6T' });
};
